"""
Notifications - Handles system notifications on Windows.
"""

import os
import sys
import subprocess
import threading


def notify_windows(title: str, message: str, sound: bool = True):
    """
    Show a Windows toast notification.
    
    Falls back to a simple message if toast notifications aren't available.
    """
    if sys.platform != "win32":
        return
    
    try:
        # Try using Windows toast notification via PowerShell
        ps_script = f'''
        [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
        [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
        
        $template = @"
        <toast>
            <visual>
                <binding template="ToastGeneric">
                    <text>{title}</text>
                    <text>{message}</text>
                </binding>
            </visual>
            <audio silent="{'false' if sound else 'true'}"/>
        </toast>
"@
        
        $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
        $xml.LoadXml($template)
        $toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
        [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Undisclosed Beat Studio").Show($toast)
        '''
        
        subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
            capture_output=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        )
    except Exception:
        # Fallback: use winsound for audio notification
        if sound:
            try:
                import winsound
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass


def notify_export_complete(filename: str, sound: bool = True):
    """Notify that an export is complete."""
    notify_windows(
        "Undisclosed Beat Studio",
        f"Export complete: {filename}",
        sound=sound
    )


def notify_batch_complete(count: int, sound: bool = True):
    """Notify that batch processing is complete."""
    notify_windows(
        "Undisclosed Beat Studio",
        f"Batch export complete: {count} videos rendered",
        sound=sound
    )


def notify_error(message: str, sound: bool = True):
    """Notify of an error."""
    notify_windows(
        "Undisclosed Beat Studio - Error",
        message,
        sound=sound
    )


def play_completion_sound():
    """Play a completion sound on Windows."""
    if sys.platform != "win32":
        return
    try:
        import winsound
        winsound.MessageBeep(winsound.MB_ICONASTERISK)
    except Exception:
        pass
