# Remote Driver Configuration

## Basic Settings

### `vendor_id` (integer, default: 3589)
USB Vendor ID of your remote device (decimal). To find this, enable `hid_scan_mode` and check the log file.

### `product_id` (integer, default: 2560)
USB Product ID of your remote device (decimal). To find this, enable `hid_scan_mode` and check the log file.

### `use_hid` (boolean, default: true)
Enable HID device support for USB/Bluetooth remotes.

### `hid_scan_mode` (boolean, default: false)
**Diagnostic mode**: Enable this to scan all HID devices and log their details. Use this to find your remote's vendor_id and product_id. After finding your device, set this back to `false`.

### `device_path` (string, default: null)
Optional: Specify a specific HID device path if auto-detection fails. Leave as `null` for automatic detection.

## Alternative Input Methods

### `use_udp` (boolean, default: false)
Enable UDP network input (for phone apps that can send swipe codes over WiFi).

### `udp_host` (string, default: "0.0.0.0")
UDP listening address.

### `udp_port` (integer, default: 50505)
UDP listening port.

### `use_keyboard` (boolean, default: false)
Enable keyboard input mode (if your remote acts as a keyboard).

### `key_actions` (object, default: {})
Map keyboard keys to Anki actions when `use_keyboard` is enabled.

Example:
```json
"key_actions": {
    "Key_PageDown": "flip",
    "Key_PageUp": "good",
    "Key_Left": "again",
    "Key_Right": "easy"
}
```

## Button Sequences

These settings are for remotes that send discrete button press codes.

### `seq_flip` (array of integers)
HID data sequence for the "flip card" button.

### `seq_again` (array of integers)
HID data sequence for the "Again" answer button.

### `seq_hard` (array of integers)
HID data sequence for the "Hard" answer button.

### `seq_good` (array of integers)
HID data sequence for the "Good" answer button.

### `seq_easy` (array of integers)
HID data sequence for the "Easy" answer button.

## Gesture Detection (Touchpad Remotes)

### `use_gestures` (boolean, default: true)
Enable gesture detection for touchpad-style remotes.

### `gesture_threshold` (integer, default: 300)
Minimum swipe distance (in device units) to trigger an action. Increase if swipes trigger too easily, decrease if they're too hard to trigger.

### `gesture_timeout` (float, default: 0.5)
Maximum time (in seconds) for a swipe gesture.

**Gesture mappings:**
- Swipe LEFT → Again (button 1)
- Swipe UP → Hard (button 2)
- Swipe RIGHT → Good (button 3)
- Swipe DOWN → Easy (button 4)

## Debugging

### `debug` (boolean, default: false)
Enable debug logging to `remote_driver.log`. Enable this if you need to:
- Find your remote's button sequences
- Diagnose connection issues
- Report bugs

**When disabled (default)**: No logging occurs, the addon runs silently.

**When enabled**: The addon will log:
- Startup information
- Connection attempts and results
- HID data received from the remote
- Disconnection/reconnection events

All logs are written to `remote_driver.log` in the addon folder.
