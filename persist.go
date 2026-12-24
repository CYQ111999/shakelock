package main

import (
	"os"
	"path/filepath"
)

const userExitFlagName = "ShakeLock.user-exit"

func userExitFlagPath() string {
	exe, err := os.Executable()
	if err != nil {
		return ""
	}
	return filepath.Join(filepath.Dir(exe), userExitFlagName)
}

func userExitFlagExists() bool {
	p := userExitFlagPath()
	if p == "" {
		return false
	}
	_, err := os.Stat(p)
	return err == nil
}

// clearUserExitFlag runs on every fresh launch (manual, logon, or watchdog).
// A fresh launch means the user wants ShakeLock active again, so future crashes
// may be recovered by the optional watchdog.
func clearUserExitFlag() {
	if p := userExitFlagPath(); p != "" {
		_ = os.Remove(p)
	}
}

// markUserExit is called only when the user exits via the tray menu, so the
// watchdog will not resurrect an intentionally closed instance.
func markUserExit() {
	p := userExitFlagPath()
	if p == "" {
		return
	}
	_ = os.WriteFile(p, []byte("user exit\n"), 0644)
}
