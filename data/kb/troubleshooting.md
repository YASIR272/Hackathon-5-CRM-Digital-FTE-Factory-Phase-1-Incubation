# CloudSync Troubleshooting Guide

## Overview

This guide covers the most common issues CloudSync users encounter
and how to resolve them. If your issue isn't listed here or the
suggested steps don't help, please contact CloudSync Support.

## Common Issues

### 1. Files Not Syncing

**Symptoms**: Files you save to your CloudSync folder don't appear
on other devices, or changes made on one device don't show up on
another.

**Possible Causes and Solutions**:

1. **Check your internet connection**: CloudSync requires an active
   internet connection to sync files. Verify you're connected to
   the internet and try loading a website to confirm.

2. **Check the CloudSync app status**: Look for the CloudSync icon
   in your system tray (Windows) or menu bar (macOS). The icon
   should show a green checkmark. If it shows a pause icon or red
   X, click it for more details.

3. **Restart the CloudSync app**: Close the app completely and
   reopen it. On Windows: right-click the tray icon > Quit, then
   relaunch. On macOS: click the menu bar icon > Quit CloudSync,
   then relaunch.

4. **Check if the file is too large**: Free plans have a maximum
   file size of 250 MB per file. Personal and above support up to
   5 GB per file.

5. **Check for file name issues**: Files with special characters
   (< > : " | ? *) or very long file paths (over 260 characters
   on Windows) may fail to sync. Rename the file and try again.

6. **Check your storage quota**: If your CloudSync storage is full,
   new files won't sync. Go to Settings > Storage to check your
   usage. Delete unnecessary files or upgrade your plan.

### 2. Login Problems

**Symptoms**: Unable to sign in to CloudSync on web, desktop, or
mobile.

**Possible Causes and Solutions**:

1. **Incorrect password**: Make sure Caps Lock is off and try again.
   If you've forgotten your password, use the "Forgot Password"
   link on the login page (see: password-reset.md).

2. **Account locked**: After 5 consecutive failed login attempts,
   your account is temporarily locked for 30 minutes. Wait and
   try again, or reset your password.

3. **Two-factor authentication (2FA) issues**: If you have 2FA
   enabled and lost access to your authenticator app, use one of
   your backup recovery codes. If you've lost those too, contact
   support for account recovery.

4. **Browser issues**: Clear your browser cache and cookies, then
   try logging in again. Try a different browser or incognito/
   private browsing mode.

5. **App version outdated**: Make sure you're running the latest
   version of the CloudSync desktop or mobile app. Older versions
   may have compatibility issues.

### 3. Slow Performance

**Symptoms**: CloudSync takes a long time to sync files, the
desktop app is sluggish, or file operations are noticeably slow.

**Possible Causes and Solutions**:

1. **Large number of files syncing**: If you recently added a
   large number of files (10,000+), the initial sync may take
   time. Check the sync progress indicator in the app.

2. **Bandwidth limitations**: CloudSync may be using too much
   bandwidth. Go to Settings > Network > Bandwidth and set upload
   and download limits.

3. **Background processes**: Other applications may be competing
   for disk or network resources. Close unnecessary apps.

4. **Antivirus interference**: Some antivirus software scans every
   file CloudSync syncs, which slows down the process. Add the
   CloudSync folder to your antivirus exclusion list.

5. **Disk space low**: If your local disk is nearly full, file
   operations will be slow. Free up disk space or enable Smart
   Sync to reduce local storage usage.

### 4. File Conflicts

**Symptoms**: You see files with "(conflict copy)" or similar
labels in your CloudSync folder.

**Possible Causes and Solutions**:

1. **What happened**: The same file was edited on two or more
   devices while offline or before sync could complete. CloudSync
   creates a conflict copy to preserve both versions.

2. **How to resolve**: Open both versions of the file (the original
   and the conflict copy). Compare the changes and merge them
   manually into one file. Delete the conflict copy when done.

3. **Prevention tips**:
   - Avoid editing the same file on multiple devices simultaneously
     unless you're using real-time co-editing.
   - Make sure sync completes (green checkmark) before editing
     files on a different device.
   - Use the "Lock file" feature (Team plan and above) to prevent
     others from editing while you work.

### 5. Storage Quota Exceeded

**Symptoms**: You receive a notification that your CloudSync
storage is full, and new files stop syncing.

**Possible Causes and Solutions**:

1. **Check your usage**: Go to Settings > Storage to see a
   breakdown of your storage usage by file type and folder.

2. **Delete unnecessary files**: Remove files you no longer need
   from your CloudSync folder. Remember to also empty the trash
   (Deleted files still count toward your quota for 30 days).

3. **Empty the trash**: Go to the CloudSync web interface > Trash,
   and click "Empty Trash" to permanently delete all trashed files
   and reclaim space.

4. **Large file audit**: Sort your files by size to identify the
   largest files. Consider moving large files you don't frequently
   access to an external drive.

5. **Upgrade your plan**: If you consistently need more storage,
   consider upgrading to a plan with more capacity (Personal:
   100 GB, Team: 1 TB, Business: Unlimited).

### 6. Desktop App Crashes

**Symptoms**: The CloudSync desktop app closes unexpectedly or
fails to start.

**Possible Causes and Solutions**:

1. **Update the app**: Download and install the latest version
   from https://www.cloudsync.example.com/download.

2. **Restart your computer**: A simple restart often resolves
   temporary issues with background processes.

3. **Check system requirements**: Ensure your operating system
   meets the minimum requirements (Windows 10+, macOS 11+,
   Ubuntu 20.04+).

4. **Reinstall the app**: Uninstall CloudSync completely, then
   download and install a fresh copy. Your cloud files won't
   be affected — they'll re-sync after installation.

5. **Check logs**: If crashes persist, find the log files at:
   - Windows: `%APPDATA%\CloudSync\logs\`
   - macOS: `~/Library/Logs/CloudSync/`
   Share these logs with CloudSync Support for investigation.

## Related Topics

- Password reset guide
- Account security settings
- Contacting support
