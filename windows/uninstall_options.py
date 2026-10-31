"""Interactive explicit opt-ins, called only by our verified product uninstaller."""
import tkinter as tk
from tkinter import ttk, messagebox

from addon_manager import AddonManager
from bundled_addon import MANIFEST, PIN
from gui_preferences import GuiPreferences
from profile_data import cleanup, preflight_cleanup, profile_root


def apply_cleanup(*, remove_data=False, remove_addon=False):
    """Preflight both choices, then apply them; partial cleanup can still occur on error."""
    manager = None
    if remove_addon:
        game = GuiPreferences(profile_root()).wow_root()
        if not game:
            raise ValueError('No verified game selection. Addon preserved.')
        manager = AddonManager(game, MANIFEST, PIN)
        manager.preflight_uninstall()
    if remove_data:
        preflight_cleanup()
    # Each operation rechecks its own safety conditions. This is not an atomic
    # transaction: a later failure can leave the first requested choice complete.
    if manager is not None:
        manager.uninstall(confirmed=True)
    if remove_data:
        cleanup(confirmed=True)


def main():
    root = tk.Tk()
    root.title('WoW Forever Level Tracker — uninstall options')
    root.geometry('560x280')
    remove_data, remove_addon = tk.BooleanVar(value=False), tk.BooleanVar(value=False)
    result = [1]
    frame = ttk.Frame(root, padding=24)
    frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='Optional cleanup', font=('Segoe UI', 16, 'bold')).pack(anchor='w')
    ttk.Checkbutton(frame, text='Remove this app’s local settings, account credentials and logs',
                    variable=remove_data).pack(anchor='w', pady=(16, 8))
    ttk.Checkbutton(frame, text='Remove the verified unchanged GuildLevelTracker addon',
                    variable=remove_addon).pack(anchor='w', pady=8)
    ttk.Label(frame, text='Both are optional. SavedVariables, other addons and server registrations are preserved.',
              wraplength=500).pack(anchor='w', pady=8)
    def proceed():
        try:
            apply_cleanup(remove_data=remove_data.get(), remove_addon=remove_addon.get())
        except (OSError, ValueError, RuntimeError):
            messagebox.showerror('Cleanup stopped',
                                 'Requested cleanup could not be verified or completed. '
                                 'Some requested cleanup may already have completed. '
                                 'Unknown/modified files are preserved. Review before retrying.', parent=root)
            return
        result[0] = 0
        root.destroy()
    ttk.Button(frame, text='Continue uninstall', command=proceed).pack(side='right', pady=8)
    ttk.Button(frame, text='Cancel', command=root.destroy).pack(side='right', padx=8, pady=8)
    root.mainloop()
    return result[0]
