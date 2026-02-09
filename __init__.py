import hid
import re
import socket
import threading
import time
from pathlib import Path
from aqt.qt import QObject, QEvent, Qt
from aqt import mw
from aqt.utils import showWarning, tooltip
from anki.hooks import addHook

ADDON_VERSION = "1.0.0"
LOG_FILE = Path(__file__).with_name("remote_driver.log")

# Global config variables (loaded at runtime)
VENDOR_ID = 3589
PRODUCT_ID = 2560
USE_HID = True
HID_SCAN_MODE = False
USE_UDP = False
UDP_HOST = "0.0.0.0"
UDP_PORT = 50505
USE_KEYBOARD = False
KEY_ACTIONS = {}
SEQ_FLIP = [0x06, 0x07, 0xef, 0x03, 0xa0, 0x06]
SEQ_AGAIN = [0x06, 0x07, 0xf4, 0x03, 0xd0, 0x0a]
SEQ_HARD = [0x06, 0x07, 0x46, 0x02, 0x00, 0x0a]
SEQ_GOOD = [0x06, 0x07, 0xf4, 0x03, 0xc8, 0x03]
SEQ_EASY = [0x06, 0x07, 0x9e, 0x04, 0x00, 0x0a]
USE_GESTURES = True
GESTURE_THRESHOLD = 300
GESTURE_TIMEOUT = 0.5
DEBUG = False
CLEAR_LOG_ON_START = False
DEVICE_PATH = None


def _show_warning(text):
    showWarning(text)


def _log(text):
    if not DEBUG:
        return
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as handle:
            handle.write(text + "\n")
            handle.flush()
    except Exception as e:
        print(f"RemoteDriver log error: {e}, tried to log: {text}")


def _load_config():
    """Load configuration from Anki's config system"""
    global VENDOR_ID, PRODUCT_ID, USE_HID, HID_SCAN_MODE, USE_UDP, UDP_HOST, UDP_PORT
    global USE_KEYBOARD, KEY_ACTIONS, SEQ_FLIP, SEQ_AGAIN, SEQ_HARD, SEQ_GOOD, SEQ_EASY
    global USE_GESTURES, GESTURE_THRESHOLD, GESTURE_TIMEOUT, DEBUG, CLEAR_LOG_ON_START, DEVICE_PATH
    
    config = mw.addonManager.getConfig(__name__) or {}
    
    VENDOR_ID = config.get("vendor_id", 3589)
    PRODUCT_ID = config.get("product_id", 2560)
    USE_HID = config.get("use_hid", True)
    HID_SCAN_MODE = config.get("hid_scan_mode", False)
    USE_UDP = config.get("use_udp", False)
    UDP_HOST = config.get("udp_host", "0.0.0.0")
    UDP_PORT = config.get("udp_port", 50505)
    USE_KEYBOARD = config.get("use_keyboard", False)
    KEY_ACTIONS = config.get("key_actions", {})
    SEQ_FLIP = config.get("seq_flip", [0x06, 0x07, 0xef, 0x03, 0xa0, 0x06])
    SEQ_AGAIN = config.get("seq_again", [0x06, 0x07, 0xf4, 0x03, 0xd0, 0x0a])
    SEQ_HARD = config.get("seq_hard", [0x06, 0x07, 0x46, 0x02, 0x00, 0x0a])
    SEQ_GOOD = config.get("seq_good", [0x06, 0x07, 0xf4, 0x03, 0xc8, 0x03])
    SEQ_EASY = config.get("seq_easy", [0x06, 0x07, 0x9e, 0x04, 0x00, 0x0a])
    USE_GESTURES = config.get("use_gestures", True)
    GESTURE_THRESHOLD = config.get("gesture_threshold", 300)
    GESTURE_TIMEOUT = config.get("gesture_timeout", 0.5)
    DEBUG = config.get("debug", False)
    CLEAR_LOG_ON_START = config.get("clear_log_on_start", False)
    DEVICE_PATH = config.get("device_path", None)
    if DEVICE_PATH and isinstance(DEVICE_PATH, str):
        DEVICE_PATH = DEVICE_PATH.encode('utf-8')

class RemoteBase(threading.Thread):
    def __init__(self):
        super().__init__()
        self.running = True
        self.last_action_time = 0
        # Gesture tracking
        self.gesture_start_pos = None
        self.gesture_start_time = None

    def flip_card(self):
        if mw.state == "review":
            # Show the answer if it's not shown
            if not mw.reviewer.state == "answer":
                mw.reviewer._showAnswer()

    def answer_card(self, choice):
        if mw.state == "review" and mw.reviewer.state == "answer":
            mw.reviewer._answerCard(choice)

    def handle_raw(self, raw):
        current_time = time.time()
        
        # Check for exact button sequences FIRST (before gesture detection)
        if current_time - self.last_action_time > 0.3:
            if self._matches(raw, SEQ_FLIP):
                mw.taskman.run_on_main(self.flip_card)
                self.last_action_time = current_time
                return
            elif self._matches(raw, SEQ_AGAIN):
                mw.taskman.run_on_main(lambda: self.answer_card(1))
                self.last_action_time = current_time
                return
            elif self._matches(raw, SEQ_HARD):
                mw.taskman.run_on_main(lambda: self.answer_card(2))
                self.last_action_time = current_time
                return
            elif self._matches(raw, SEQ_GOOD):
                mw.taskman.run_on_main(lambda: self.answer_card(3))
                self.last_action_time = current_time
                return
            elif self._matches(raw, SEQ_EASY):
                mw.taskman.run_on_main(lambda: self.answer_card(4))
                self.last_action_time = current_time
                return
        
        # Try gesture detection if enabled
        if USE_GESTURES and len(raw) >= 6 and raw[0] == 0x06:
            self._handle_gesture(raw)

    def _handle_gesture(self, raw):
        """Handle touchpad gesture data: [6, flags, x_lsb, x_msb, y_lsb, y_msb]"""
        try:
            flags = raw[1]
            x = raw[2] | (raw[3] << 8)
            y = raw[4] | (raw[5] << 8)
            
            # Touch start/active (bit 0, 1, or 2 set in flags)
            if flags & 0x07:
                if self.gesture_start_pos is None:
                    self.gesture_start_pos = (x, y)
                    self.gesture_start_time = time.time()
            # Touch end (flags == 0)
            else:
                if self.gesture_start_pos:
                    dx = x - self.gesture_start_pos[0]
                    dy = y - self.gesture_start_pos[1]
                    duration = time.time() - self.gesture_start_time
                    
                    # Only trigger if within timeout and past debounce
                    if duration < GESTURE_TIMEOUT and time.time() - self.last_action_time > 0.5:
                        # Determine swipe direction (prioritize larger axis)
                        if abs(dx) > abs(dy) and abs(dx) > GESTURE_THRESHOLD:
                            if dx > 0:
                                mw.taskman.run_on_main(lambda: self.answer_card(3))
                            else:
                                mw.taskman.run_on_main(lambda: self.answer_card(1))
                            self.last_action_time = time.time()
                        elif abs(dy) > GESTURE_THRESHOLD:
                            if dy > 0:
                                mw.taskman.run_on_main(lambda: self.answer_card(4))
                            else:
                                mw.taskman.run_on_main(lambda: self.answer_card(2))
                            self.last_action_time = time.time()
                    
                    self.gesture_start_pos = None
                    self.gesture_start_time = None
        except Exception:
            pass

    @staticmethod
    def _matches(raw, seq):
        if raw[:len(seq)] == seq:
            return True
        # Some devices include a report ID in the first byte
        if len(raw) >= len(seq) + 1 and raw[0] == 0x00 and raw[1:1 + len(seq)] == seq:
            return True
        return False


class RemoteThread(RemoteBase):
    def run(self):
        # SCAN MODE: Try opening ALL HID devices to find the remote
        if HID_SCAN_MODE:
            print("=== HID SCAN MODE ACTIVE ===")
            print("Will try to open all HID devices. Press remote buttons to identify it.")
            _log("=== HID SCAN MODE ACTIVE ===")
            _log("Will try to open all HID devices. Press remote buttons to identify it.")
            try:
                all_devices = list(hid.enumerate())
                for idx, info in enumerate(all_devices):
                    path = info.get('path')
                    vid = info.get('vendor_id', 0)
                    pid = info.get('product_id', 0)
                    _log(f"\nTrying device #{idx}: vid=0x{vid:04x} pid=0x{pid:04x} path={path}")
                    try:
                        test_dev = hid.device()
                        test_dev.open_path(path)
                        test_dev.set_nonblocking(1)
                        _log(f"  ✓ Opened successfully! Listening for 3 seconds...")
                        
                        # Listen for 3 seconds
                        start = time.time()
                        while time.time() - start < 3:
                            data = test_dev.read(64)
                            if data:
                                raw = list(data[:20])  # First 20 bytes
                                _log(f"  📡 DATA RECEIVED: {raw}")
                        test_dev.close()
                        _log(f"  Closed device #{idx}")
                    except Exception as e:
                        _log(f"  ✗ Could not open: {e}")
                
                _log("\n=== SCAN COMPLETE ===")
                _log("Check the log for '📡 DATA RECEIVED' lines.")
                _log("Set DEVICE_PATH to the path of the device that shows your button presses.")
                return
            except Exception as e:
                _log(f"Scan error: {e}")
                return
        
        # NORMAL MODE: Keep trying to connect until successful or stopped
        shown_warning = False
        connection_attempts = 0
        
        while self.running:
            device = None
            connection_attempts += 1
            
            if DEBUG:
                _log(f"Connection attempt #{connection_attempts}")
            
            try:
                # If DEVICE_PATH is hardcoded, try it first
                if DEVICE_PATH and isinstance(DEVICE_PATH, bytes):
                    try:
                        device = hid.device()
                        device.open_path(DEVICE_PATH)
                        device.set_nonblocking(1)
                        if DEBUG:
                            _log("✓ Opened via hardcoded path")
                    except Exception:
                        device = None
                
                # If hardcoded path failed or not set, enumerate and find device
                if not device:
                    all_devices = list(hid.enumerate())
                    matches = [info for info in all_devices 
                              if info.get("vendor_id") == VENDOR_ID 
                              and info.get("product_id") == PRODUCT_ID]
                    
                    if DEBUG and matches:
                        _log(f"Found {len(matches)} matching device(s)")
                    
                    if matches:
                        for idx, info in enumerate(matches):
                            path = info.get("path")
                            try:
                                device = hid.device()
                                device.open_path(path)
                                device.set_nonblocking(1)
                                if DEBUG:
                                    _log(f"✓ Remote connected (device #{idx+1})")
                                break
                            except Exception:
                                device = None
                
                # If we got a device, enter read loop
                if device:
                    mw.taskman.run_on_main(lambda: tooltip("Remote connected", period=2000))
                    
                    # Successfully connected - read loop
                    while self.running:
                        try:
                            data = device.read(64)
                            if data:
                                self.handle_raw(list(data))
                            time.sleep(0.01)
                        except Exception:
                            # Device disconnected during use
                            if DEBUG:
                                _log("Remote disconnected")
                            mw.taskman.run_on_main(lambda: tooltip("Remote disconnected, reconnecting...", period=2000))
                            break
                    
                    device.close()
                else:
                    raise Exception("No device opened")
                
            except Exception:
                # Failed to connect - show warning once, then retry silently
                if not shown_warning:
                    if DEBUG:
                        _log("Remote not found, will keep trying...")
                    shown_warning = True
                
                # Wait before retrying
                time.sleep(2)
                continue


class UdpRemoteThread(RemoteBase):
    def run(self):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.bind((UDP_HOST, UDP_PORT))
            sock.settimeout(0.2)
        except Exception as e:
            err_text = f"UDP Driver Error: {e}"
            mw.taskman.run_on_main(lambda text=err_text: _show_warning(text))
            return

        while self.running:
            try:
                data, _addr = sock.recvfrom(1024)
                if data:
                    raw = _decode_payload(data)
                    if raw:
                        self.handle_raw(raw)
            except socket.timeout:
                continue
            except Exception:
                break
        sock.close()


def _decode_payload(data):
    # Accept raw bytes or ASCII hex strings like "06 07 ef 03 a0 06"
    if not isinstance(data, (bytes, bytearray)):
        return None
    try:
        text = data.decode("ascii").strip()
        tokens = re.findall(r"0x[0-9a-fA-F]{2}|[0-9a-fA-F]{2}", text)
        if tokens:
            return [int(t, 16) for t in tokens]
    except Exception:
        pass
    return list(data)


def _action_from_key(key_name, mod_text):
    return KEY_ACTIONS.get((key_name, mod_text))


def _action_to_choice(action):
    return {"again": 1, "hard": 2, "good": 3, "easy": 4}.get(action)


class KeyboardRemote(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            key_name = Qt.Key(event.key()).name
            mods = event.modifiers()
            mod_parts = []
            if mods & Qt.KeyboardModifier.ControlModifier:
                mod_parts.append("Ctrl")
            if mods & Qt.KeyboardModifier.AltModifier:
                mod_parts.append("Alt")
            if mods & Qt.KeyboardModifier.ShiftModifier:
                mod_parts.append("Shift")
            if mods & Qt.KeyboardModifier.MetaModifier:
                mod_parts.append("Meta")
            mod_text = "+".join(mod_parts)

            action = _action_from_key(key_name, mod_text)
            if action and mw.state == "review":
                if action == "flip":
                    mw.taskman.run_on_main(RemoteBase().flip_card)
                else:
                    choice = _action_to_choice(action)
                    if choice:
                        mw.taskman.run_on_main(lambda c=choice: RemoteBase().answer_card(c))
                return True
        return False

# --- Start/Stop Boilerplate ---
driver_thread = None
udp_thread = None
keyboard_filter = None

def start_driver():
    global driver_thread, udp_thread, keyboard_filter
    
    # Load configuration
    _load_config()
    
    # Clear log if requested
    if CLEAR_LOG_ON_START:
        try:
            LOG_FILE.unlink(missing_ok=True)
        except Exception:
            pass
    
    if DEBUG:
        _log(f"=== RemoteDriver starting (version {ADDON_VERSION}) ===")
    
    if USE_HID:
        driver_thread = RemoteThread()
        driver_thread.start()
    if USE_UDP:
        udp_thread = UdpRemoteThread()
        udp_thread.start()
    if USE_KEYBOARD and keyboard_filter is None:
        keyboard_filter = KeyboardRemote()
        mw.app.installEventFilter(keyboard_filter)

def stop_driver():
    global driver_thread, udp_thread, keyboard_filter
    if driver_thread:
        driver_thread.running = False
    if udp_thread:
        udp_thread.running = False
    if keyboard_filter:
        mw.app.removeEventFilter(keyboard_filter)
        keyboard_filter = None

addHook("profileLoaded", start_driver)
addHook("unloadProfile", stop_driver)
