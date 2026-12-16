// The engine (js/harfiyen.js run in-process with JavaScriptCore) and what it does to rich text and to a pasteboard.
// The bundle carries its own copy of the two JS files and needs nothing else (no Python, no path to the checkout).
import AppKit
import JavaScriptCore

final class Engine {
    private let context: JSContext
    private let restoreFunction: JSValue
    private let tidyFunction: JSValue?

    init?(resources: URL) {
        guard let context = JSContext() else { return nil }
        self.context = context
        // JavaScriptCore alone has no atob (browsers and Node do), and the engine unpacks its data with it.
        let atob: @convention(block) (String) -> String = { s in
            guard let d = Data(base64Encoded: s, options: .ignoreUnknownCharacters) else { return "" }
            return String(d.map { Character(UnicodeScalar($0)) })
        }
        context.setObject(atob, forKeyedSubscript: "atob" as NSString)
        for name in ["harfiyen-data.js", "harfiyen.js"] {
            guard let source = try? String(contentsOf: resources.appendingPathComponent(name), encoding: .utf8) else { return nil }
            context.evaluateScript(source)
            if context.exception != nil { return nil }
        }
        guard let f = context.objectForKeyedSubscript("harfiyen")?.objectForKeyedSubscript("restore"), !f.isUndefined else { return nil }
        restoreFunction = f
        tidyFunction = context.objectForKeyedSubscript("harfiyen")?.objectForKeyedSubscript("tidy")
    }

    /// Opt-in: also write de/da apart or joined and the apostrophe after names ("Ankarada" -> "Ankara'da").
    ///     defaults write io.github.kaanyuceturk.harfiyen tidy -bool true
    /// Looked up at every use, so switching it needs no restart.
    var tidyWanted: Bool {
        CommandLine.arguments.contains("--tidy") || CFPreferencesAppSynchronize(kCFPreferencesCurrentApplication) && UserDefaults.standard.bool(forKey: "tidy")
    }

    /// The places the tidy step changes in a restored text, last one first (so they can be replaced one by one).
    func tidyEdits(_ text: String) -> [(NSRange, String)] {
        guard tidyWanted, let words = tidyFunction?.call(withArguments: [text])?.objectForKeyedSubscript("words")?.toArray() as? [[String: Any]] else {
            context.exception = nil
            return []
        }
        return words.reversed().compactMap { w in
            guard let s = w["start"] as? Int, let e = w["end"] as? Int, let new = w["restored"] as? String, new != w["original"] as? String else { return nil }
            return (NSRange(location: s, length: e - s), new)
        }
    }

    /// Both steps on plain text.
    func fix(_ text: String) -> String? {
        guard let r = restore(text) else { return nil }
        let out = NSMutableString(string: r)
        for (range, new) in tidyEdits(r) { out.replaceCharacters(in: range, with: new) }
        return out as String
    }

    func restore(_ text: String) -> String? {
        let r = restoreFunction.call(withArguments: [text])
        if context.exception != nil { context.exception = nil; return nil }
        return r?.isString == true ? r!.toString() : nil
    }
}

/// The same rich text with only the changed letters replaced. nil when the engine failed or changed the length
/// (it never should: every Turkish letter is one UTF-16 unit, like the letter it replaces). The tidy step, when wanted,
/// comes after that and replaces whole words; a word takes the formatting of its first letter.
func restored(_ rich: NSAttributedString, with engine: Engine) -> NSAttributedString? {
    let old = rich.string as NSString
    guard let s = engine.restore(rich.string) else { return nil }
    let new = s as NSString
    guard old.length == new.length else { return nil }
    let out = NSMutableAttributedString(attributedString: rich)
    for i in 0..<old.length where old.character(at: i) != new.character(at: i) {
        out.replaceCharacters(in: NSRange(location: i, length: 1), with: new.substring(with: NSRange(location: i, length: 1)))
    }
    for (range, text) in engine.tidyEdits(s) { out.replaceCharacters(in: range, with: text) }
    return out
}

enum Outcome { case unreadable, same, changed }

/// Restores the text `pboard` holds, richest form first (RTFD, RTF, plain). Whatever form came in goes back on it,
/// with plain text beside it. `marks` are extra empty types to declare (see selection.swift).
func restoreContents(of pboard: NSPasteboard, with engine: Engine, marks: [NSPasteboard.PasteboardType] = []) -> Outcome {
    func put(_ data: Data?, _ type: NSPasteboard.PasteboardType?, _ text: String) {
        pboard.clearContents()
        pboard.declareTypes((type.map { [$0] } ?? []) + [.string] + marks, owner: nil)
        if let type = type, let data = data { pboard.setData(data, forType: type) }
        pboard.setString(text, forType: .string)
        for m in marks { pboard.setData(Data(), forType: m) }
    }
    if let d = pboard.data(forType: .rtfd), let rich = NSAttributedString(rtfd: d, documentAttributes: nil),
       let r = restored(rich, with: engine),
       let back = r.rtfd(from: NSRange(location: 0, length: r.length), documentAttributes: [.documentType: NSAttributedString.DocumentType.rtfd]) {
        put(back, .rtfd, r.string)
        return r.string == rich.string ? .same : .changed
    }
    if let d = pboard.data(forType: .rtf), let rich = NSAttributedString(rtf: d, documentAttributes: nil),
       let r = restored(rich, with: engine),
       let back = r.rtf(from: NSRange(location: 0, length: r.length), documentAttributes: [.documentType: NSAttributedString.DocumentType.rtf]) {
        put(back, .rtf, r.string)
        return r.string == rich.string ? .same : .changed
    }
    if let s = pboard.string(forType: .string), let r = engine.fix(s) {
        put(nil, nil, r)
        return r == s ? .same : .changed
    }
    return .unreadable
}
