# Publishing Checklist - Remote Driver

## ✅ Production-Ready Code Changes

- [x] Set `DEBUG = False` by default in config.json
- [x] Removed hardcoded DEVICE_PATH (now loads from config)
- [x] Implemented configuration system via Anki's config.json
- [x] Added auto-reconnect functionality
- [x] Graceful error handling (no crashes when remote unplugged)
- [x] Logging only active when debug mode enabled
- [x] Version set to 1.0.0
- [x] No linter errors

## ✅ Documentation Created

- [x] **README.md** - Main user documentation with quick start guide
- [x] **config.md** - Detailed configuration reference  
- [x] **config.json** - Default configuration with sensible values
- [x] **manifest.json** - Addon metadata for Anki 2.1.50+
- [x] **LICENSE** - MIT License file
- [x] **ANKIWEB_DESCRIPTION.md** - Copy-paste description for AnkiWeb
- [x] **PUBLISHING.md** - Complete publishing guide

## 📋 Pre-Publishing Steps (Do These Before Upload)

### 1. Final Testing

```bash
# Test with your remote
# 1. Restart Anki (remote unplugged)
# 2. Plug in remote - should auto-connect within 2 seconds
# 3. Open a flashcard review
# 4. Test all buttons/gestures
# 5. Unplug remote - should show "reconnecting..." tooltip
# 6. Replug remote - should reconnect automatically
```

### 2. Clean Up Files

```bash
cd "/Users/oskargryglewski/Library/Application Support/Anki2/addons21/MyRemoteDriver"

# Remove log files
rm -f remote_driver.log

# Remove Python cache
rm -rf __pycache__

# Remove system files
rm -f .DS_Store
```

### 3. Update Manifest

Edit `manifest.json`:
- Add your name/email as author
- Add GitHub URL if you create a repository  
- Verify version is "1.0.0"

### 4. Create Package

```bash
cd "/Users/oskargryglewski/Library/Application Support/Anki2/addons21"

# Create the .ankiaddon file
zip -r remote_driver.ankiaddon MyRemoteDriver/ \
    -x "*.pyc" \
    -x "*__pycache__*" \
    -x "*.log" \
    -x ".DS_Store" \
    -x "*/PUBLISHING*.md"
```

### 5. Local Installation Test

```bash
# 1. Rename current addon folder
mv MyRemoteDriver MyRemoteDriver_backup

# 2. In Anki: Tools → Add-ons → Install from file
#    Select remote_driver.ankiaddon

# 3. Restart Anki and test

# 4. If successful, delete MyRemoteDriver_backup
# If issues found, restore backup and fix
```

## 🌐 Publishing to AnkiWeb

### Step 1: Create AnkiWeb Account
- Go to https://ankiweb.net
- Sign up and verify email

### Step 2: Upload Add-on
1. Login at https://ankiweb.net/shared/upload
2. Fill form:
   - **Title**: Remote Driver
   - **Tags**: remote, controller, gesture, touchpad, presentation, clicker, wireless
   - **Description**: Copy from ANKIWEB_DESCRIPTION.md
   - **Upload**: remote_driver.ankiaddon
3. Submit and wait for approval

### Step 3: After Approval
- Note the assigned add-on ID (e.g., 123456789)
- Update manifest.json with the ID
- Create version 1.0.1 with the updated ID
- Re-upload

## 📢 Post-Publishing

### Announce Your Add-on

1. **Reddit r/Anki**:
   ```
   Title: [Add-on Release] Remote Driver - Control Anki with Wireless Remotes
   
   I created an add-on that lets you control Anki reviews with a wireless
   remote/presentation clicker. It supports gesture swipes on touchpad
   remotes and auto-reconnects when you plug/unplug the device.
   
   [Link to AnkiWeb]
   [Link to documentation]
   ```

2. **Anki Forums**: Post in Add-ons section
3. **GitHub**: Create repository for issue tracking (optional but recommended)

### Monitor and Support

- Check AnkiWeb comments weekly
- Respond to issues
- Create GitHub issues for tracking bugs
- Plan updates based on feedback

## 🔄 Future Updates Workflow

1. Make changes in development
2. Test thoroughly
3. Update version number (1.0.0 → 1.0.1)
4. Update CHANGELOG
5. Package and upload to AnkiWeb
6. Announce changes

## ✨ Your Add-on Is Ready!

All code and documentation is production-ready. Follow the checklist above to publish.

Good luck! 🚀
