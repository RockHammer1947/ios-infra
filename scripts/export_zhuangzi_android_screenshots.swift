import Foundation
import CoreGraphics
import ImageIO
import CryptoKit

// Mechanical PNG export only: strip an unused, fully opaque alpha channel.
// The AppScreen composition and real Android pixels are not retouched.
func require(_ value: Bool, _ message: String) throws {
    if !value { throw NSError(domain: "ZhuangziScreenshotExport", code: 1, userInfo: [NSLocalizedDescriptionKey: message]) }
}
func hash(_ data: Data) -> String { SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined() }
func pixels(_ image: CGImage) throws -> Data {
    var bytes = Data(count: image.width * image.height * 4)
    try bytes.withUnsafeMutableBytes { buffer in
        let context = CGContext(data: buffer.baseAddress, width: image.width, height: image.height,
            bitsPerComponent: 8, bytesPerRow: image.width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue)
        try require(context != nil, "RGBA decode failed")
        context!.draw(image, in: CGRect(x: 0, y: 0, width: image.width, height: image.height))
    }
    return bytes
}
func writeOwned(_ data: Data, _ url: URL) throws {
    if FileManager.default.fileExists(atPath: url.path) {
        try require(try Data(contentsOf: url) == data, "Refuse to overwrite a different existing export: \(url.path)")
    } else { try data.write(to: url, options: .atomic) }
}

try require(CommandLine.arguments.count == 3, "Usage: swift export_zhuangzi_android_screenshots.swift INPUT_DIR OUTPUT_DIR")
let source = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
let output = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
var records: [[String: Any]] = []
for index in 1...7 {
    let name = "zhuangzi-android-v4-en-\(index).png"
    let inputURL = source.appendingPathComponent(name)
    let input = try Data(contentsOf: inputURL)
    guard let imageSource = CGImageSourceCreateWithData(input as CFData, nil),
          let image = CGImageSourceCreateImageAtIndex(imageSource, 0, nil) else { fatalError("Invalid source: \(name)") }
    try require(image.width == 1080 && image.height == 1920, "Incorrect dimensions: \(name)")
    let rgba = try pixels(image)
    var rgb = Data(capacity: image.width * image.height * 3)
    for offset in stride(from: 0, to: rgba.count, by: 4) {
        try require(rgba[offset + 3] == 255, "Source has real transparency; do not silently flatten it")
        rgb.append(contentsOf: rgba[offset..<(offset + 3)])
    }
    let provider = CGDataProvider(data: rgb as CFData)!
    let rgbImage = CGImage(width: image.width, height: image.height, bitsPerComponent: 8, bitsPerPixel: 24,
        bytesPerRow: image.width * 3, space: CGColorSpace(name: CGColorSpace.sRGB)!,
        bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.none.rawValue), provider: provider,
        decode: nil, shouldInterpolate: false, intent: .defaultIntent)!
    let encoded = NSMutableData()
    let destination = CGImageDestinationCreateWithData(encoded, "public.png" as CFString, 1, nil)!
    CGImageDestinationAddImage(destination, rgbImage, nil)
    try require(CGImageDestinationFinalize(destination), "PNG encode failed")
    let data = encoded as Data
    try require(data[24] == 8 && data[25] == 2, "Expected 24-bit RGB PNG, no alpha")
    let reopened = CGImageSourceCreateWithData(data as CFData, nil)!
    try require(try pixels(CGImageSourceCreateImageAtIndex(reopened, 0, nil)!) == rgba, "Pixel change in RGB export")
    try writeOwned(data, output.appendingPathComponent(name))
    records.append(["file": name, "width": 1080, "height": 1920, "bitsPerPixel": 24, "hasAlpha": false,
        "sourceSHA256": hash(input), "sha256": hash(data), "decodedRGBUnchanged": true])
    print("Verified RGB, unchanged pixels: \(name)")
}
let manifest: [String: Any] = ["appscreenProjectId": "project_1794006264254", "locale": "en-US",
    "status": "local-prepared-not-uploaded", "sourceKind": "actual Android emulator, AAB4-derived R8 verification APK",
    "candidateAABSHA256": "706958443d2bca24a8618ca4a1005238522aa989549708c7013394883663f00c",
    "screenshots": records]
let metadata = try JSONSerialization.data(withJSONObject: manifest, options: [.prettyPrinted, .sortedKeys])
try writeOwned(metadata + Data([10]), output.appendingPathComponent("manifest.json"))
