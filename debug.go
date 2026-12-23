package main

import (
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"sync"
	"sync/atomic"
	"time"
	"unsafe"
)

// Win32 x64 struct size guards: mismatches cause silent stack/heap corruption.
var (
	_ [48]byte  = [unsafe.Sizeof(Msg{})]byte{}
	_ [80]byte  = [unsafe.Sizeof(WNDCLASSEXW{})]byte{}
	_ [976]byte = [unsafe.Sizeof(NOTIFYICONDATAW{})]byte{}
)

var (
	dbgMu   sync.Mutex
	dbgFile *os.File
	msgSeq  atomic.Uint64
	loopSeq atomic.Uint64
)

func watchdog(stop <-chan struct{}) {
	if os.Getenv("SHAKELOCK_DEBUG") == "" {
		return
	}
	dbg("watchdog start")
	ticker := time.NewTicker(500 * time.Millisecond)
	defer ticker.Stop()
	last := loopSeq.Load()
	stalledSince := time.Now()
	reported := false
	for {
		select {
		case <-stop:
			return
		case <-ticker.C:
			cur := loopSeq.Load()
			if cur != last {
				last = cur
				stalledSince = time.Now()
				reported = false
				continue
			}
			if reported || time.Since(stalledSince) < 3*time.Second {
				continue
			}
			reported = true
			buf := make([]byte, 1<<20)
			n := runtime.Stack(buf, true)
			dbg("WATCHDOG HUNG! phase=%v seq=%d\n%s", phase, cur, buf[:n])
		}
	}
}

// dbg writes stage markers only when SHAKELOCK_DEBUG is set.
func dbg(format string, args ...interface{}) {
	if os.Getenv("SHAKELOCK_DEBUG") == "" {
		return
	}
	dbgMu.Lock()
	defer dbgMu.Unlock()
	if dbgFile == nil {
		exe, err := os.Executable()
		path := "_debug.log"
		if err == nil {
			path = filepath.Join(filepath.Dir(exe), "_debug.log")
		}
		f, err := os.OpenFile(path, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0644)
		if err != nil {
			return
		}
		dbgFile = f
	}
	fmt.Fprintf(dbgFile, "%d %s\n", time.Now().UnixMilli(), fmt.Sprintf(format, args...))
	dbgFile.Sync()
}
