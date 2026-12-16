// For apps that hand nothing to the Services menu (WhatsApp for Mac is a Mac Catalyst app: no service shows there,
// and a Services key does nothing): a global key of our own, and then by keyboard what the user would do by hand.
// Copy the selection with ⌘C, restore the letters on the clipboard, paste with ⌘V, put the old clipboard back.
// Pressing keys in another app needs the user's permission: System Settings > Privacy & Security > Accessibility
// (macOS 27: under Device Control and Data Access).
import AppKit
import Carbon.HIToolbox

/// The key that types `letter` in the current keyboard layout: ⌘C is wherever "c" is, and that is not the same key
/// on every layout (Turkish F has "v" there). `fallback` (the US position) serves layouts without Latin letters.
func keyCode(for letter: String, fallback: CGKeyCode) -> CGKeyCode {
    guard let source = TISCopyCurrentKeyboardLayoutInputSource()?.takeRetainedValue(),
          let raw = TISGetInputSourceProperty(source, kTISPropertyUnicodeKeyLayoutData) else { return fallback }
    let data = Unmanaged<CFData>.fromOpaque(raw).takeUnretainedValue() as Data
    return data.withUnsafeBytes { bytes -> CGKeyCode in
        guard let layout = bytes.bindMemory(to: UCKeyboardLayout.self).baseAddress else { return fallback }
        for code in UInt16(0)..<UInt16(127) {
            var dead: UInt32 = 0
            var count = 0
            var chars = [UniChar](repeating: 0, count: 4)
            let status = UCKeyTranslate(layout, code, UInt16(kUCKeyActionDown), 0, UInt32(LMGetKbdType()),
                                        OptionBits(kUCKeyTranslateNoDeadKeysMask), &dead, chars.count, &count, &chars)
            if status == noErr && count > 0 && String(utf16CodeUnits: chars, count: count) == letter { return code }
        }
        return fallback
    }
}

/// ⌘ + key, sent to whichever app is in front.
func pressCommand(_ key: CGKeyCode) { press(key, .maskCommand) }

func press(_ key: CGKeyCode, _ flags: CGEventFlags) {
    let source = CGEventSource(stateID: .combinedSessionState)
    for down in [true, false] {
        let event = CGEvent(keyboardEventSource: source, virtualKey: key, keyDown: down)
        event?.flags = flags
        event?.setIntegerValueField(.eventSourceUserData, value: ownEvent)
        event?.post(tap: .cghidEventTap)
    }
}

/// The entry is usually started with a key of its own (say ⌃⌥⌘,): those keys must be up again, or the app in
/// front would see ⌃⌥⌘C instead of ⌘C.
func waitForModifierKeysUp(limit: TimeInterval) {
    let held: CGEventFlags = [.maskCommand, .maskControl, .maskAlternate, .maskShift]
    let end = Date().addingTimeInterval(limit)
    while Date() < end && !CGEventSource.flagsState(.combinedSessionState).intersection(held).isEmpty { RunLoop.current.run(until: Date().addingTimeInterval(0.02)) }   // not asleep: key events pass through this program (auto.swift)
}

typealias ClipboardCopy = [[(NSPasteboard.PasteboardType, Data)]]

func snapshot(of pboard: NSPasteboard) -> ClipboardCopy {
    (pboard.pasteboardItems ?? []).map { item in item.types.compactMap { type in item.data(forType: type).map { (type, $0) } } }
}

func put(_ copy: ClipboardCopy, on pboard: NSPasteboard) {
    pboard.clearContents()
    let items = copy.map { pairs -> NSPasteboardItem in
        let item = NSPasteboardItem()
        for (type, data) in pairs { item.setData(data, forType: type) }
        return item
    }
    if !items.isEmpty { pboard.writeObjects(items) }
}

/// True when this program may press keys in other apps. With `ask`, macOS shows its own question the first time
/// and lists the program under Accessibility for the user to switch on.
func mayPressKeys(ask: Bool) -> Bool {
    AXIsProcessTrustedWithOptions([kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: ask] as CFDictionary)
}

/// Hands out the restored text only when an app asks for it, so we know when the paste has really read it.
final class LazyData: NSObject, NSPasteboardItemDataProvider {
    let data: [NSPasteboard.PasteboardType: Data]
    var counting = false
    var read: [String] = []
    init(_ data: [NSPasteboard.PasteboardType: Data]) { self.data = data }
    func pasteboard(_ pasteboard: NSPasteboard?, item: NSPasteboardItem, provideDataForType type: NSPasteboard.PasteboardType) {
        if counting { read.append(type.rawValue) }
        if let d = data[type] { item.setData(d, forType: type) }
    }
}

/// Waits while still handling events (the data requests above arrive through the run loop).
func spin(until done: () -> Bool, limit: TimeInterval) {
    let end = Date().addingTimeInterval(limit)
    while !done() && Date() < end { RunLoop.current.run(until: Date().addingTimeInterval(0.02)) }
}

/// Apps where ⌥⇧↑ does something else (a terminal gets an escape sequence, an editor doubles the line): there only a real selection counts.
let selectionOnly = ["com.apple.Terminal", "com.googlecode.iterm2", "com.mitchellh.ghostty", "net.kovidgoyal.kitty", "org.alacritty",
                     "com.github.wez.wezterm", "dev.warp.Warp-Stable", "com.microsoft.VSCode", "com.todesktop.230313mzl4w4u92", "dev.zed.Zed"]

/// Copy, restore, paste, put the old clipboard back. Returns what happened, for the log (never the text itself).
func fixSelection(with engine: Engine) -> String {
    let pboard = NSPasteboard.general
    waitForModifierKeysUp(limit: 2)
    let old = snapshot(of: pboard)
    let before = pboard.changeCount
    pressCommand(keyCode(for: "c", fallback: CGKeyCode(kVK_ANSI_C)))
    spin(until: { pboard.changeCount != before }, limit: 1)
    var typed = false                                                        // true: we selected it, not the user
    if pboard.changeCount == before, !selectionOnly.contains(NSWorkspace.shared.frontmostApplication?.bundleIdentifier ?? "") {
        press(CGKeyCode(kVK_UpArrow), [.maskAlternate, .maskShift, .maskNumericPad, .maskSecondaryFn])      // select back to the start of the paragraph
        typed = true
        spin(until: { false }, limit: 0.08)
        pressCommand(keyCode(for: "c", fallback: CGKeyCode(kVK_ANSI_C)))
        spin(until: { pboard.changeCount != before }, limit: 1)
    }
    /// Our own selection goes away again, with the cursor back at its end.
    func release() { if typed { press(CGKeyCode(kVK_RightArrow), [.maskNumericPad, .maskSecondaryFn]) } }
    guard pboard.changeCount != before else { release(); NSSound.beep(); return "nothing copied (no text before the cursor, or ⌘C did not reach the app)" }
    spin(until: { false }, limit: 0.08)                                      // the app may still be adding forms
    let types = (typed ? "(no selection: paragraph) " : "") + (pboard.types ?? []).map { $0.rawValue }.joined(separator: " ")
    // Restore on a private pasteboard, then offer the result on the clipboard lazily.
    let work = NSPasteboard.withUniqueName()
    defer { work.releaseGlobally() }
    put(snapshot(of: pboard), on: work)
    switch restoreContents(of: work, with: engine) {
    case .unreadable:
        release(); NSSound.beep(); put(old, on: pboard); return "copied, but no text in it: " + types
    case .same:
        release(); put(old, on: pboard); return "nothing to change (" + types + ")"
    case .changed:
        break
    }
    var fresh: [NSPasteboard.PasteboardType: Data] = [:]
    for (type, data) in snapshot(of: work).first ?? [] { fresh[type] = data }
    let lazy = LazyData(fresh)
    let item = NSPasteboardItem()
    // Clipboard managers leave out what carries these two marks (nspasteboard.org).
    for mark in ["org.nspasteboard.TransientType", "org.nspasteboard.AutoGeneratedType"] { item.setData(Data(), forType: NSPasteboard.PasteboardType(mark)) }
    item.setDataProvider(lazy, forTypes: Array(fresh.keys))
    pboard.clearContents()
    pboard.writeObjects([item])
    let mine = pboard.changeCount
    spin(until: { false }, limit: 0.05)
    lazy.counting = true                     // reads before this were clipboard watchers, not the paste
    let pressed = Date()
    pressCommand(keyCode(for: "v", fallback: CGKeyCode(kVK_ANSI_V)))
    spin(until: { !lazy.read.isEmpty || pboard.changeCount != mine }, limit: 3)
    if pboard.changeCount != mine { return "copied " + types + "; something else was copied before the paste" }
    if lazy.read.isEmpty {
        return "copied " + types + "; ⌘V sent but nothing read the clipboard in 3 s: the restored text stays on the clipboard"
    }
    let after = String(format: "%.2f", Date().timeIntervalSince(pressed))
    spin(until: { false }, limit: 0.5)                                       // let it read the other forms too
    if pboard.changeCount == mine { put(old, on: pboard) }
    return "copied " + types + "; paste read " + lazy.read.joined(separator: " ") + " after \(after) s; old clipboard back"
}

/// A key combination that works in every app, also in those that show no Services (WhatsApp, Messages).
/// RegisterEventHotKey itself needs no permission; pressing ⌘C / ⌘V afterwards does (mayPressKeys).
var hotKeyAction: (() -> Void)?

func registerHotKey(keyCode: CGKeyCode, modifiers: UInt32) -> Bool {
    var spec = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
    let handler: EventHandlerUPP = { _, _, _ in
        DispatchQueue.main.async { hotKeyAction?() }
        return noErr
    }
    guard InstallEventHandler(GetApplicationEventTarget(), handler, 1, &spec, nil, nil) == noErr else { return false }
    var ref: EventHotKeyRef?
    let id = EventHotKeyID(signature: OSType(0x6861_7266), id: 1)          // 'harf'
    return RegisterEventHotKey(UInt32(keyCode), modifiers, id, GetApplicationEventTarget(), 0, &ref) == noErr
}
