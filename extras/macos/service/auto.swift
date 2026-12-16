// Restoring while you type, and a one-key way to do it by hand. Only with --stay.
//
// Automatic (in the apps the user switched on): when a sentence ends (space after . ! ?, Return, or a short pause after
// . ! ?) the text left of the cursor is read through the Accessibility interface, the last sentence is restored and only the
// changed letters and words are replaced. Nothing typed is collected: of the keys only "was it a sentence end" is looked at.
// A field whose text cannot be read is never touched, so text can never be deleted on a guess.
//
// Right ⌥ pressed and released alone: takes the last change back; with nothing to take back it restores the paragraph left of
// the cursor (or the selection). A sentence that was taken back is not changed automatically again.
import AppKit
import Carbon.HIToolbox

/// Set on every key event this program sends, so that it does not react to its own keys.
let ownEvent: Int64 = 0x6861_7266

struct Edit { let range: NSRange; let old: String; let new: String }

// MARK: text left of the cursor

struct Field {
    let element: AXUIElement
    let caret: Int
    let selected: Int

    /// The text field that has the keyboard focus in an app; nil when there is none or it does not tell its cursor.
    init?(pid: pid_t) {
        let app = AXUIElementCreateApplication(pid)
        AXUIElementSetMessagingTimeout(app, 0.25)
        guard let f = Field.get(app, kAXFocusedUIElementAttribute), CFGetTypeID(f) == AXUIElementGetTypeID() else { return nil }
        self.init(element: f as! AXUIElement)
    }

    init?(element: AXUIElement) {
        AXUIElementSetMessagingTimeout(element, 0.25)
        if (Field.get(element, kAXSubroleAttribute) as? String) == kAXSecureTextFieldSubrole { return nil }
        guard let v = Field.get(element, kAXSelectedTextRangeAttribute), CFGetTypeID(v) == AXValueGetTypeID() else { return nil }
        var r = CFRange()
        guard AXValueGetValue(v as! AXValue, .cfRange, &r), r.location >= 0, r.location != kCFNotFound else { return nil }
        self.element = element
        caret = r.location + r.length
        selected = r.length
    }

    static func get(_ e: AXUIElement, _ name: String) -> CFTypeRef? {
        var v: CFTypeRef?
        return AXUIElementCopyAttributeValue(e, name as CFString, &v) == .success ? v : nil
    }

    func text(_ range: NSRange) -> String? {
        if range.length == 0 { return "" }
        var r = CFRange(location: range.location, length: range.length)
        var v: CFTypeRef?
        if let p = AXValueCreate(.cfRange, &r),
           AXUIElementCopyParameterizedAttributeValue(element, kAXStringForRangeParameterizedAttribute as CFString, p, &v) == .success,
           let s = v as? String, (s as NSString).length == range.length { return s }
        guard let all = Field.get(element, kAXValueAttribute) as? NSString, NSMaxRange(range) <= all.length else { return nil }
        return all.substring(with: range)
    }

    func select(_ range: NSRange) -> Bool {
        var r = CFRange(location: range.location, length: range.length)
        guard let p = AXValueCreate(.cfRange, &r) else { return false }
        return AXUIElementSetAttributeValue(element, kAXSelectedTextRangeAttribute as CFString, p) == .success
    }

    /// Replaces each range (positions in the field, last one first) and checks every result. Returns how many were done.
    func replace(_ edits: [Edit]) -> Int {
        var done = 0, shift = 0
        for e in edits {
            guard text(e.range) == e.old, select(e.range),
                  AXUIElementSetAttributeValue(element, kAXSelectedTextAttribute as CFString, e.new as CFString) == .success,
                  text(NSRange(location: e.range.location, length: (e.new as NSString).length)) == e.new else { break }
            done += 1
            shift += (e.new as NSString).length - e.range.length
        }
        _ = select(NSRange(location: caret + shift, length: 0))
        return done
    }
}

/// Line ends, and the sign that stands for a picture or a table in a text.
let lineEnds = CharacterSet.newlines.union(CharacterSet(charactersIn: String(UnicodeScalar(0xFFFC as UInt16)!)))

func paragraphStart(_ text: NSString) -> Int {
    let b = text.rangeOfCharacter(from: lineEnds, options: .backwards)
    return b.location == NSNotFound ? 0 : NSMaxRange(b)
}

/// Start of the last sentence of a text that ends at the cursor.
func lastSentenceStart(_ text: NSString) -> Int {
    let start = paragraphStart(text)
    let ends = try! NSRegularExpression(pattern: "(?<![0-9])[.!?…]+[\"'”’)\\]»]*\\h+(?=\\S)")
    if let m = ends.matches(in: text as String, range: NSRange(location: start, length: text.length - start)).last { return NSMaxRange(m.range) }
    return start
}

func applying(_ edits: [Edit], to text: String, offset: Int = 0) -> String {
    let out = NSMutableString(string: text)
    for e in edits { out.replaceCharacters(in: NSRange(location: e.range.location - offset, length: e.range.length), with: e.new) }
    return out as String
}

/// The edits (last one first) that undo the given ones.
func inverse(_ edits: [Edit]) -> [Edit] {
    var shift = 0
    var out: [Edit] = []
    for e in edits.reversed() {
        let n = (e.new as NSString).length
        out.append(Edit(range: NSRange(location: e.range.location + shift, length: n), old: e.new, new: e.old))
        shift += n - e.range.length
    }
    return out.reversed()
}

// MARK: keys of our own

func typeText(_ s: String) {
    let source = CGEventSource(stateID: .combinedSessionState)
    var part: [UniChar] = []
    func flush() {
        guard !part.isEmpty else { return }
        for down in [true, false] {
            let e = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: down)
            e?.flags = []
            e?.keyboardSetUnicodeString(stringLength: part.count, unicodeString: part)
            e?.setIntegerValueField(.eventSourceUserData, value: ownEvent)
            e?.post(tap: .cghidEventTap)
        }
        part = []
    }
    for ch in s { if part.count + ch.utf16.count > 16 { flush() }; part += Array(ch.utf16) }
    flush()
}

// MARK: the watcher

final class Watcher {
    enum Way { case direct, keys, clipboard }
    struct Change { let pid: pid_t; let start: Int; let new: String; let old: String; let undo: [Edit]; let way: Way }

    let engine: Engine
    private var tap: CFMachPort?
    private var lastWasEnd = false
    private var pause: Timer?
    private var optionDown: Date?
    private var last: Change?
    private var takenBack: [String] = []          // in memory only
    private var keyTyped: [String] = []           // apps that take no direct replacement: typed over instead
    private var busy = false
    var changed: (() -> Void)?

    init(engine: Engine) { self.engine = engine }

    var front: NSRunningApplication? { NSWorkspace.shared.frontmostApplication }
    var running: Bool { tap != nil }

    static var autoOn: Bool {
        get { UserDefaults.standard.object(forKey: "auto") as? Bool ?? true }
        set { UserDefaults.standard.set(newValue, forKey: "auto") }
    }
    static var autoApps: [String] {
        get { UserDefaults.standard.stringArray(forKey: "autoApps") ?? [] }
        set { UserDefaults.standard.set(newValue, forKey: "autoApps") }
    }
    func isAuto(_ id: String?) -> Bool {
        guard let id = id else { return false }
        return Watcher.autoOn && Watcher.autoApps.contains(id) && !selectionOnly.contains(id)
    }

    /// Needs the Accessibility permission; false until it is given.
    func start() -> Bool {
        if tap != nil { return true }
        guard mayPressKeys(ask: false) else { return false }
        let types: [CGEventType] = [.keyDown, .flagsChanged, .leftMouseDown, .rightMouseDown, .otherMouseDown]
        let mask = types.reduce(CGEventMask(0)) { $0 | (1 << CGEventMask($1.rawValue)) }
        let call: CGEventTapCallBack = { _, type, event, me in
            let w = Unmanaged<Watcher>.fromOpaque(me!).takeUnretainedValue()
            return w.handle(type, event) ? Unmanaged.passUnretained(event) : nil
        }
        guard let t = CGEvent.tapCreate(tap: .cgSessionEventTap, place: .headInsertEventTap, options: .defaultTap, eventsOfInterest: mask,
                                        callback: call, userInfo: Unmanaged.passUnretained(self).toOpaque()) else { return false }
        CFRunLoopAddSource(CFRunLoopGetMain(), CFMachPortCreateRunLoopSource(nil, t, 0), .commonModes)
        CGEvent.tapEnable(tap: t, enable: true)
        tap = t
        _ = engine.edits("Isinma cumlesi, bende geldim.")      // the first call decodes the tables
        return true
    }

    /// false: the event is held back (we send it again ourselves).
    private func handle(_ type: CGEventType, _ event: CGEvent) -> Bool {
        if type == .tapDisabledByTimeout || type == .tapDisabledByUserInput {
            if let t = tap { CGEvent.tapEnable(tap: t, enable: true) }
            return true
        }
        if busy || event.getIntegerValueField(.eventSourceUserData) == ownEvent { return true }
        pause?.invalidate()
        if type == .flagsChanged { option(event); return true }
        optionDown = nil
        if last?.way == .clipboard { last = nil }              // after another key or click ⌘Z would mean something else
        guard type == .keyDown else { lastWasEnd = false; return true }
        let wasEnd = lastWasEnd
        lastWasEnd = false
        guard isAuto(front?.bundleIdentifier), !IsSecureEventInputEnabled(),
              event.flags.intersection([.maskCommand, .maskControl]).isEmpty else { return true }
        var n = 0
        var chars = [UniChar](repeating: 0, count: 4)
        event.keyboardGetUnicodeString(maxStringLength: 4, actualStringLength: &n, unicodeString: &chars)
        let typed = String(utf16CodeUnits: chars, count: n)
        let key = Int(event.getIntegerValueField(.keyboardEventKeycode))
        if key == kVK_Return || key == kVK_ANSI_KeypadEnter { return !sentenceEnded("return", then: event) }
        if typed == " " { return wasEnd ? !sentenceEnded("space", then: event) : true }
        if [".", "!", "?", "…"].contains(typed) || (wasEnd && ["\"", "'", "”", "’", ")", "»"].contains(typed)) {
            lastWasEnd = true
            pause = Timer.scheduledTimer(withTimeInterval: 1.2, repeats: false) { [weak self] _ in _ = self?.sentenceEnded("pause", then: nil) }
        }
        return true
    }

    /// Right ⌥ down and up again within 0.4 s, nothing else in between.
    private func option(_ event: CGEvent) {
        let right = event.getIntegerValueField(.keyboardEventKeycode) == Int64(kVK_RightOption)
        let others = event.flags.intersection([.maskCommand, .maskControl, .maskShift, .maskSecondaryFn])
        if right && event.flags.contains(.maskAlternate) && others.isEmpty { optionDown = Date(); return }
        if right, let d = optionDown, Date().timeIntervalSince(d) < 0.4, others.isEmpty {
            DispatchQueue.main.async { self.byHand() }
        }
        optionDown = nil
    }

    /// Restores the sentence before the cursor. true: the key that ended it was held back and is sent again by us.
    private func sentenceEnded(_ why: String, then event: CGEvent?) -> Bool {
        guard let app = front, isAuto(app.bundleIdentifier) else { return false }
        let t0 = Date()
        func log(_ s: String) { note("auto (\(why)) in \(app.bundleIdentifier ?? "?"): \(s), \(Int(Date().timeIntervalSince(t0) * 1000)) ms") }
        guard let field = Field(pid: app.processIdentifier) else { log("no readable text field"); return false }
        guard field.selected == 0, field.caret > 0 else { return false }
        let from = max(0, field.caret - 1000)
        guard let before = field.text(NSRange(location: from, length: field.caret - from)) else { log("text not readable"); return false }
        let start = lastSentenceStart(before as NSString)
        let sentence = (before as NSString).substring(from: start)
        guard !takenBack.contains(sentence.trimmingCharacters(in: .whitespaces)), !engine.looksForeign(sentence) else { return false }
        return change(field, app, sentence, at: from + start, then: event, log: log)
    }

    /// true: changed by typing over, the event was sent again.
    private func change(_ field: Field, _ app: NSRunningApplication, _ text: String, at start: Int, then event: CGEvent?, log: (String) -> Void) -> Bool {
        let edits = engine.edits(text).map { Edit(range: NSRange(location: start + $0.range.location, length: $0.range.length), old: $0.old, new: $0.new) }
        guard let first = edits.last else { return false }
        let new = applying(edits, to: text, offset: start), id = app.bundleIdentifier ?? "?"
        func remember(_ way: Way) { last = Change(pid: app.processIdentifier, start: start, new: new, old: text, undo: inverse(edits), way: way) }
        if !keyTyped.contains(id) {
            let n = field.replace(edits)
            if n == edits.count { remember(.direct); log("\(n) places changed"); return false }
            if n > 0 { last = nil; log("stopped after \(n) of \(edits.count) places"); return false }
            guard field.text(NSRange(location: start, length: (text as NSString).length)) == text else { log("the field answered strangely, left"); return false }
            keyTyped.append(id)
        }
        typeOver(text, with: new, from: first.range.location - start)
        remember(.keys)
        log("\(edits.count) places typed over")
        if let again = event?.copy() {
            again.setIntegerValueField(.eventSourceUserData, value: ownEvent)
            again.post(tap: .cghidEventTap)
            return true
        }
        return false
    }

    /// Deletes from the first changed letter to the cursor and types the new text. The old text was read just before.
    private func typeOver(_ old: String, with new: String, from: Int) {
        for _ in (old as NSString).substring(from: from) { press(CGKeyCode(kVK_Delete), []) }
        typeText((new as NSString).substring(from: from))
    }

    func byHand() {
        guard !busy, let app = front, !IsSecureEventInputEnabled() else { return }
        busy = true
        defer { busy = false; changed?() }
        func log(_ s: String) { note("right ⌥ in \(app.bundleIdentifier ?? "?"): " + s) }
        let field = Field(pid: app.processIdentifier)
        if let l = last, l.pid == app.processIdentifier {
            last = nil
            if l.way == .clipboard { pressCommand(keyCode(for: "z", fallback: CGKeyCode(kVK_ANSI_Z))); log("taken back with ⌘Z"); return }
            if let f = field, f.selected == 0, f.text(NSRange(location: l.start, length: (l.new as NSString).length)) == l.new {
                takenBack.append(l.old.trimmingCharacters(in: .whitespaces))
                if takenBack.count > 50 { takenBack.removeFirst() }
                if l.way == .direct { log("taken back, \(f.replace(l.undo)) of \(l.undo.count) places"); return }
                let end = l.start + (l.new as NSString).length
                if f.caret >= end, let tail = f.text(NSRange(location: end, length: f.caret - end)) {
                    typeOver(l.new + tail, with: l.old + tail, from: (l.undo.last?.range.location ?? l.start) - l.start)
                    log("taken back by typing over")
                    return
                }
            }
        }
        if !selectionOnly.contains(app.bundleIdentifier ?? ""), let f = field, f.selected == 0, f.caret > 0 {
            let from = max(0, f.caret - 4000)
            if let before = f.text(NSRange(location: from, length: f.caret - from)) {
                let start = paragraphStart(before as NSString), text = (before as NSString).substring(from: start)
                if engine.edits(text).isEmpty { log("nothing to change"); return }
                _ = change(f, app, text, at: from + start, then: nil, log: log)
                return
            }
        }
        let result = fixSelection(with: engine)
        if result.contains("paste read") { last = Change(pid: app.processIdentifier, start: 0, new: "", old: "", undo: [], way: .clipboard) }
        log(result)
    }
}

// MARK: menu bar

final class Menu: NSObject, NSMenuDelegate {
    let watcher: Watcher, engine: Engine
    let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)

    init(_ watcher: Watcher, _ engine: Engine) {
        self.watcher = watcher
        self.engine = engine
        super.init()
        item.button?.title = "ğ"
        item.button?.font = .systemFont(ofSize: 15, weight: .semibold)
        item.button?.toolTip = "harfiyen"
        let menu = NSMenu()
        menu.delegate = self
        menu.autoenablesItems = false
        item.menu = menu
        NSWorkspace.shared.notificationCenter.addObserver(self, selector: #selector(refresh), name: NSWorkspace.didActivateApplicationNotification, object: nil)
        refresh()
    }

    /// Dim when nothing happens by itself in the app in front.
    @objc func refresh() { item.button?.appearsDisabled = !(watcher.running && watcher.isAuto(watcher.front?.bundleIdentifier)) }

    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        func add(_ title: String, _ action: Selector?, on: Bool = false, enabled: Bool = true) {
            let i = NSMenuItem(title: title, action: action, keyEquivalent: "")
            i.target = self; i.state = on ? .on : .off; i.isEnabled = enabled && action != nil
            menu.addItem(i)
        }
        if !watcher.running { add("İzin gerekli: Accessibility ayarını aç…", #selector(openSettings)); menu.addItem(.separator()) }
        let id = watcher.front?.bundleIdentifier ?? "", name = watcher.front?.localizedName ?? "?"
        add("Yazarken otomatik düzelt", #selector(toggleAuto), on: Watcher.autoOn)
        if selectionOnly.contains(id) { add("\(name): burada otomatik çalışmaz", nil) }
        else { add("\(name) içinde otomatik", #selector(toggleApp), on: Watcher.autoApps.contains(id), enabled: Watcher.autoOn && !id.isEmpty) }
        add("de/da ve kesme işareti", #selector(toggleTidy), on: engine.tidyWanted)
        menu.addItem(.separator())
        add("Sağ ⌥: geri al ya da paragrafı düzelt", nil)
        menu.addItem(.separator())
        add("harfiyen’den çık", #selector(quit))
    }

    @objc func toggleAuto() { Watcher.autoOn.toggle(); refresh() }
    @objc func toggleApp() {
        guard let id = watcher.front?.bundleIdentifier else { return }
        if Watcher.autoApps.contains(id) { Watcher.autoApps.removeAll { $0 == id } } else { Watcher.autoApps.append(id) }
        note("automatic in \(id): \(Watcher.autoApps.contains(id))")
        refresh()
    }
    @objc func toggleTidy() { UserDefaults.standard.set(!engine.tidyWanted, forKey: "tidy") }
    @objc func openSettings() {
        _ = mayPressKeys(ask: true)
        NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.settings.PrivacySecurity.extension?Privacy_Accessibility")!)
    }
    @objc func quit() { NSApp.terminate(nil) }
}
