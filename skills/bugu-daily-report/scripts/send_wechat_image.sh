#!/usr/bin/env bash
set -euo pipefail

# send_wechat_image.sh — Send an image to a macOS Desktop WeChat 4.x chat safely.
# Features:
#   - Zero third-party dependencies (native macOS Swift + AppKit + CoreGraphics + Apple Vision OCR)
#   - Never blindly presses Enter on WeChat 4.x's "搜索网络结果" web-search dropdown
#   - Uses Apple Vision OCR to locate the exact row under 群聊 / 联系人 / 功能 / 最常使用 and click it
#   - Verifies the opened chat header via OCR before pasting & sending (aborts on mismatch)
#   - Copies Finder-native file URL (NSURL) to clipboard so WeChat 4.x Qt pastes full-resolution inline image
#   - Automatically reads default target group from ~/.config/bugu-daily-report/config.json if --chat is omitted
#
# Required macOS Permissions (System Settings -> Privacy & Security):
#   1. 辅助功能 (Accessibility)
#   2. 屏幕与系统音频录制 (Screen & System Audio Recording)

usage() {
  cat <<'EOF'
Usage:
  send_wechat_image.sh --image <image_path> [--chat <chat_name>] [--config <config_json>] [--dry-run | --paste-only | --send] [--current-chat]

Options:
  --image <path>   Path to image file (.jpg/.png) (required)
  --chat <name>    Exact WeChat contact or group name to search (defaults to wechat_target_group in config)
  --config <path>  Optional local config JSON (default: ~/.config/bugu-daily-report/config.json)
  --dry-run        Run pre-flight checks only; do not interact with WeChat
  --paste-only     Open chat, verify header, paste image into input box without sending (default)
  --send           Open chat, verify header, paste image, and press Return to send
  --current-chat   Skip search & OCR; dismiss any popup and paste/send into the currently open chat (debugging only)
  -h, --help       Show this help
EOF
}

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: send_wechat_image.sh only supports macOS Desktop WeChat." >&2
  exit 1
fi

CHAT_NAME=""
IMAGE_PATH=""
CONFIG_PATH="${HOME}/.config/bugu-daily-report/config.json"
MODE="paste-only"
CURRENT_CHAT="false"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --chat)
      CHAT_NAME="${2:-}"
      shift 2
      ;;
    --image)
      IMAGE_PATH="${2:-}"
      shift 2
      ;;
    --config)
      CONFIG_PATH="${2:-}"
      shift 2
      ;;
    --dry-run)
      MODE="dry-run"
      shift
      ;;
    --paste-only)
      MODE="paste-only"
      shift
      ;;
    --send)
      MODE="send"
      shift
      ;;
    --current-chat)
      CURRENT_CHAT="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$IMAGE_PATH" ]]; then
  echo "ERROR: --image is required." >&2
  usage >&2
  exit 2
fi

if [[ "$CURRENT_CHAT" != "true" && -z "$CHAT_NAME" && -f "$CONFIG_PATH" ]]; then
  CHAT_NAME="$(/usr/bin/python3 -c 'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); print(d.get("wechat_target_group",""))' "$CONFIG_PATH" 2>/dev/null || true)"
fi

if [[ "$CURRENT_CHAT" != "true" && -z "$CHAT_NAME" ]]; then
  echo "ERROR: --chat is required (or set wechat_target_group in $CONFIG_PATH)." >&2
  usage >&2
  exit 2
fi

if [[ ! -f "$IMAGE_PATH" ]]; then
  echo "ERROR: Image file not found: $IMAGE_PATH" >&2
  exit 1
fi

ABS_IMAGE_PATH="$(cd "$(dirname "$IMAGE_PATH")" && pwd)/$(basename "$IMAGE_PATH")"

exec /usr/bin/swift - "$CHAT_NAME" "$ABS_IMAGE_PATH" "$MODE" "$CURRENT_CHAT" <<'SWIFT'
import Foundation
import AppKit
import ApplicationServices
import CoreGraphics
import Vision

let args = CommandLine.arguments
guard args.count >= 5 else {
    fputs("ERROR: Missing arguments\n", stderr)
    exit(2)
}
let chatName = args[1]
let imagePath = args[2]
let mode = args[3]
let currentChatOnly = (args[4] == "true")

// 1. Check Accessibility permission
if !AXIsProcessTrusted() {
    fputs("""
    ERROR: macOS Accessibility permission is not granted (AXIsProcessTrusted == false).
    Please enable it in: 系统设置 -> 隐私与安全性 -> 辅助功能
    (Enable your host Agent app and any parent daemon that launches it.)
    \n
    """, stderr)
    exit(3)
}

// 2. Check Screen Recording permission (required for OCR search targeting & header verification)
let hasScreenAccess = CGPreflightScreenCaptureAccess()
if !currentChatOnly && !hasScreenAccess {
    fputs("""
    ERROR: macOS Screen Recording permission is not active yet (CGPreflightScreenCaptureAccess == false).
    This permission is required so Vision OCR can accurately click 群聊/功能 (skipping 搜索网络结果) and verify the chat header before sending.
    Please:
      1. Enable your host Agent app (and any parent daemon that launches it) in:
         系统设置 -> 隐私与安全性 -> 屏幕与系统音频录制
      2. Quit and reopen the host app if macOS requires a restart to apply Screen Recording permission.
    \n
    """, stderr)
    exit(3)
}

// 3. Verify WeChat is running
let wechatApps = NSRunningApplication.runningApplications(withBundleIdentifier: "com.tencent.xinWeChat")
guard let wechat = wechatApps.first else {
    fputs("ERROR: WeChat desktop client (com.tencent.xinWeChat) is not running. Please open and log in to WeChat first.\n", stderr)
    exit(1)
}

// 4. Verify image can be loaded and inspect pixel dimensions
guard let image = NSImage(contentsOfFile: imagePath),
      let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    fputs("ERROR: Failed to load image from path: \(imagePath)\n", stderr)
    exit(1)
}
let pixelW = cgImage.width
let pixelH = cgImage.height

if mode == "dry-run" {
    print("DRY_RUN_OK: WeChat running (pid \(wechat.processIdentifier)), Accessibility=true, ScreenRecording=\(hasScreenAccess), image=\(pixelW)x\(pixelH)px.")
    print("  Target chat : \(currentChatOnly ? "<current-chat>" : chatName)")
    print("  Image file  : \(imagePath)")
    exit(0)
}

// --- Helpers ---

func sleepMs(_ ms: useconds_t) {
    usleep(ms * 1000)
}

func sendKey(_ keyCode: CGKeyCode, flags: CGEventFlags = []) {
    guard let src = CGEventSource(stateID: .hidSystemState),
          let down = CGEvent(keyboardEventSource: src, virtualKey: keyCode, keyDown: true),
          let up = CGEvent(keyboardEventSource: src, virtualKey: keyCode, keyDown: false) else {
        fputs("ERROR: Failed to create CGEvent for keyCode \(keyCode)\n", stderr)
        exit(4)
    }
    down.flags = flags
    up.flags = flags
    down.post(tap: .cghidEventTap)
    usleep(35_000)
    up.post(tap: .cghidEventTap)
    usleep(60_000)
}

func clickAt(_ point: CGPoint) {
    guard let src = CGEventSource(stateID: .hidSystemState),
          let move = CGEvent(mouseEventSource: src, mouseType: .mouseMoved, mouseCursorPosition: point, mouseButton: .left),
          let down = CGEvent(mouseEventSource: src, mouseType: .leftMouseDown, mouseCursorPosition: point, mouseButton: .left),
          let up = CGEvent(mouseEventSource: src, mouseType: .leftMouseUp, mouseCursorPosition: point, mouseButton: .left) else {
        return
    }
    move.post(tap: .cghidEventTap)
    usleep(35_000)
    down.post(tap: .cghidEventTap)
    usleep(45_000)
    up.post(tap: .cghidEventTap)
    usleep(90_000)
}

func getMainWeChatWindowRect() -> CGRect? {
    let axApp = AXUIElementCreateApplication(wechat.processIdentifier)
    var val: CFTypeRef?
    guard AXUIElementCopyAttributeValue(axApp, kAXWindowsAttribute as CFString, &val) == .success,
          let wins = val as? [AXUIElement] else {
        return nil
    }
    var target: AXUIElement? = nil
    for w in wins {
        var titleRef: CFTypeRef?
        if AXUIElementCopyAttributeValue(w, kAXTitleAttribute as CFString, &titleRef) == .success,
           let title = titleRef as? String, title == "微信" {
            target = w
            break
        }
    }
    guard let win = target ?? wins.first else { return nil }
    AXUIElementPerformAction(win, kAXRaiseAction as CFString)
    var posRef: CFTypeRef?
    var sizeRef: CFTypeRef?
    var pos = CGPoint.zero
    var size = CGSize.zero
    if AXUIElementCopyAttributeValue(win, kAXPositionAttribute as CFString, &posRef) == .success, let p = posRef {
        AXValueGetValue(p as! AXValue, .cgPoint, &pos)
    }
    if AXUIElementCopyAttributeValue(win, kAXSizeAttribute as CFString, &sizeRef) == .success, let s = sizeRef {
        AXValueGetValue(s as! AXValue, .cgSize, &size)
    }
    if size.width > 200 && size.height > 200 {
        return CGRect(origin: pos, size: size)
    }
    return nil
}

struct OcrHit {
    let text: String
    let screenX: CGFloat
    let screenY: CGFloat
}

func ocrScreenRect(_ rect: CGRect) -> [OcrHit] {
    let tmpPath = "/tmp/bugu_wechat_ocr_\(ProcessInfo.processInfo.processIdentifier).png"
    defer { try? FileManager.default.removeItem(atPath: tmpPath) }

    let rArg = "\(Int(rect.origin.x)),\(Int(rect.origin.y)),\(Int(rect.size.width)),\(Int(rect.size.height))"
    let proc = Process()
    proc.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
    proc.arguments = ["-x", "-R", rArg, tmpPath]
    try? proc.run()
    proc.waitUntilExit()

    guard proc.terminationStatus == 0,
          let img = NSImage(contentsOfFile: tmpPath),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        return []
    }

    let req = VNRecognizeTextRequest()
    req.recognitionLanguages = ["zh-Hans", "en-US"]
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false

    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([req])

    var hits: [OcrHit] = []
    for obs in req.results ?? [] {
        guard let top = obs.topCandidates(1).first else { continue }
        let bb = obs.boundingBox
        let sx = rect.origin.x + bb.midX * rect.size.width
        let sy = rect.origin.y + (1.0 - bb.midY) * rect.size.height
        hits.append(OcrHit(text: top.string, screenX: sx, screenY: sy))
    }
    return hits.sorted { $0.screenY < $1.screenY }
}

func normalize(_ s: String) -> String {
    var stripped = s.replacingOccurrences(of: "…", with: "")
        .replacingOccurrences(of: " ", with: "")
        .replacingOccurrences(of: "（", with: "(")
        .replacingOccurrences(of: "）", with: ")")
        .replacingOccurrences(of: "【", with: "[")
        .replacingOccurrences(of: "】", with: "]")
        .lowercased()
    while stripped.hasSuffix(".") || stripped.hasSuffix("·") {
        stripped.removeLast()
    }
    return stripped
}

func nameMatches(observed: String, target: String) -> Bool {
    let obs = normalize(observed)
    let tgt = normalize(target)
    if obs.isEmpty || tgt.isEmpty { return false }
    if obs == tgt { return true }
    if obs.contains(tgt) { return true }
    if obs.count >= 5 && tgt.hasPrefix(obs) { return true }
    if let range = obs.range(of: "(") {
        let base = String(obs[..<range.lowerBound])
        if base == tgt || (base.count >= 5 && tgt.hasPrefix(base)) { return true }
    }
    return false
}

// Save previous clipboard string if any
let pb = NSPasteboard.general
let prevString = pb.string(forType: .string)

// 5. Bring WeChat main window ("微信") to front
let openProc = Process()
openProc.executableURL = URL(fileURLWithPath: "/usr/bin/open")
openProc.arguments = ["-a", "WeChat"]
try? openProc.run()
openProc.waitUntilExit()
wechat.activate(options: [.activateAllWindows])
sleepMs(500)

guard let mainWinRect = getMainWeChatWindowRect() else {
    fputs("ERROR: Could not find WeChat main window bounds.\n", stderr)
    exit(1)
}
sleepMs(300)

if !currentChatOnly {
    // 6. Focus main WeChat window via explicit click on top-left search box (handles cases where
    //    another WeChat sub-window like "微信 (窗口)" held keyboard focus), then paste chat name.
    pb.clearContents()
    pb.setString(chatName, forType: .string)
    sleepMs(100)

    let searchBoxPoint = CGPoint(
        x: mainWinRect.origin.x + 150,
        y: mainWinRect.origin.y + 32
    )
    clickAt(searchBoxPoint)
    sleepMs(300)
    sendKey(3, flags: .maskCommand) // Cmd+F fallback if sidebar was on another tab
    sleepMs(350)
    sendKey(0, flags: .maskCommand) // Cmd+A
    sleepMs(120)
    sendKey(51) // Delete
    sleepMs(150)
    sendKey(9, flags: .maskCommand) // Cmd+V
    sleepMs(1200)

    // 7. OCR the search dropdown region (below search box, left column)
    let dropdownRect = CGRect(
        x: mainWinRect.origin.x + 35,
        y: mainWinRect.origin.y + 52,
        width: min(360, mainWinRect.size.width * 0.42),
        height: min(560, mainWinRect.size.height - 80)
    )
    let hits = ocrScreenRect(dropdownRect)

    // Walk top-to-bottom: strictly skip "搜索网络结果", accept items under 群聊/联系人/功能/最常使用, stop at 聊天记录
    enum Section { case unknown, web, valid, stop }
    var section: Section = .unknown
    var matchedHit: OcrHit? = nil
    let validHeaders = ["群聊", "联系人", "功能", "最常使用", "公众号"]
    let stopHeaders = ["聊天记录", "搜一搜", "文章", "小程序"]

    for h in hits {
        let t = h.text.trimmingCharacters(in: .whitespacesAndNewlines)
        if t.contains("搜索网络结果") {
            section = .web
            continue
        }
        if validHeaders.contains(where: { t == $0 || t.hasPrefix($0) }) && t.count <= 6 {
            section = .valid
            continue
        }
        if stopHeaders.contains(where: { t == $0 || t.hasPrefix($0) }) && t.count <= 6 {
            section = .stop
            break
        }
        if section == .valid && nameMatches(observed: t, target: chatName) {
            matchedHit = h
            break
        }
    }

    guard let clickTarget = matchedHit else {
        let dumpText = hits.map { "[\(Int($0.screenY))] \($0.text)" }.joined(separator: " | ")
        fputs("ERROR: Could not locate \"\(chatName)\" under 群聊/联系人/功能 in WeChat search dropdown.\n", stderr)
        fputs("OCR dropdown hits: \(dumpText)\n", stderr)
        sendKey(53)
        exit(6)
    }

    clickAt(CGPoint(x: clickTarget.screenX, y: clickTarget.screenY))
    sleepMs(800)

    // 8. Verify right-hand chat header matches target chat before pasting/sending
    let headerRect = CGRect(
        x: mainWinRect.origin.x + 290,
        y: mainWinRect.origin.y + 5,
        width: max(300, mainWinRect.size.width - 360),
        height: 62
    )
    let headerHits = ocrScreenRect(headerRect)
    let headerMatched = headerHits.contains { nameMatches(observed: $0.text, target: chatName) }
    if !headerMatched {
        let hdrDump = headerHits.map { $0.text }.joined(separator: " | ")
        fputs("ERROR: Safety abort! Opened chat header does not match \"\(chatName)\".\n", stderr)
        fputs("Observed header OCR: \(hdrDump)\n", stderr)
        exit(6)
    }
} else {
    sendKey(53)
    sleepMs(300)
}

// 9. Copy image file URL to clipboard (Finder-native format for WeChat 4.x Qt, preserves 100% original resolution)
let fileURL = URL(fileURLWithPath: imagePath) as NSURL
pb.clearContents()
let wroteImage = pb.writeObjects([fileURL])
if !wroteImage {
    fputs("ERROR: Failed to write image file URL to system pasteboard.\n", stderr)
    exit(5)
}
sleepMs(250)

// 10. Focus chat input box and paste image
wechat.activate(options: [.activateAllWindows])
let inputPoint = CGPoint(
    x: mainWinRect.origin.x + mainWinRect.size.width * 0.52,
    y: mainWinRect.origin.y + mainWinRect.size.height - 55
)
clickAt(inputPoint)
sleepMs(250)
sendKey(9, flags: .maskCommand) // Cmd+V
sleepMs(1000)

if mode == "send" {
    sendKey(36) // Return to send
    sleepMs(500)
    print("SENT_OK: Verified and sent image to WeChat chat \"\(currentChatOnly ? "<current-chat>" : chatName)\".")
} else {
    print("PASTE_ONLY_OK: Verified and pasted image into WeChat chat \"\(currentChatOnly ? "<current-chat>" : chatName)\" (not sent yet).")
}

// Restore previous clipboard text if it existed
if let prev = prevString {
    sleepMs(500)
    pb.clearContents()
    pb.setString(prev, forType: .string)
}
SWIFT
