// Mechanical platform export of the publisher-selected black/gold Kun-Peng art.
// Run: swift scripts/prepare_zhuangzi_icons.swift <repository-root>
import AppKit
import ImageIO
import UniformTypeIdentifiers

let root = URL(fileURLWithPath: CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : FileManager.default.currentDirectoryPath)
let fm = FileManager.default
let artwork = root.appendingPathComponent("Products/Zhuangzi/Store/Artwork/Brand")
let sourceURL = artwork.appendingPathComponent("Concepts/b-kun-peng.png")
guard let source = CGImageSourceCreateWithURL(sourceURL as CFURL, nil),
      let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else { fatalError("Missing approved B source") }
let rgb = CGColorSpace(name: CGColorSpace.sRGB)!
func context(_ size: Int, opaque: Bool = false) -> CGContext {
    CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: size * 4,
              space: rgb, bitmapInfo: opaque ? CGImageAlphaInfo.noneSkipLast.rawValue : CGImageAlphaInfo.premultipliedLast.rawValue)!
}
// The selected art has a black background. Measure visible gold radially so
// Android's adaptive mask cannot crop the wing/tail. No creative regeneration.
let scan = CGContext(data: nil, width: image.width, height: image.height, bitsPerComponent: 8,
                     bytesPerRow: image.width * 4, space: rgb,
                     bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
scan.draw(image, in: CGRect(x: 0, y: 0, width: image.width, height: image.height))
let pixels = scan.data!.assumingMemoryBound(to: UInt8.self)
var visibleRadius = 0.0
for y in 0..<image.height { for x in 0..<image.width {
    let p = (y * image.width + x) * 4
    let luminance = (0.2126 * Double(pixels[p]) + 0.7152 * Double(pixels[p+1]) + 0.0722 * Double(pixels[p+2])) / 255
    if luminance > 0.035 {
        visibleRadius = max(visibleRadius, hypot(Double(x) + 0.5 - Double(image.width)/2,
                                                 Double(y) + 0.5 - Double(image.height)/2))
    }
}}
precondition(visibleRadius > 0 && image.width == image.height, "Expected square black/gold art")
let mark = scan.makeImage()!
let black = CGColor(gray: 0, alpha: 1)
// Theme icons use the artwork's luminance as a mask rather than an opaque box.
let maskPixels = scan.data!.assumingMemoryBound(to: UInt8.self)
for y in 0..<image.height { for x in 0..<image.width {
    let p = (y * image.width + x) * 4
    let luma = (0.2126 * Double(maskPixels[p]) + 0.7152 * Double(maskPixels[p+1]) + 0.0722 * Double(maskPixels[p+2])) / 255
    let a = UInt8(max(0, min(255, (luma - 0.025) / 0.4 * 255)))
    maskPixels[p] = a; maskPixels[p+1] = a; maskPixels[p+2] = a; maskPixels[p+3] = a
}}
let themeMark = scan.makeImage()!
let adaptiveScale = (30.0 / 108.0) * Double(image.width) / visibleRadius

func render(_ size: Int, artworkScale: Double = 1, opaque: Bool, monochrome: Bool = false, round: Bool = false) -> CGImage {
    let c = context(size, opaque: opaque && !round)
    let bounds = CGRect(x: 0, y: 0, width: size, height: size)
    if round { c.addEllipse(in: bounds); c.clip() }
    if opaque { c.setFillColor(black); c.fill(bounds) }
    let w = Double(size) * artworkScale, h = w
    c.interpolationQuality = .high
    c.draw(monochrome ? themeMark : mark, in: CGRect(x: (Double(size)-w)/2, y: (Double(size)-h)/2, width: w, height: h))
    return c.makeImage()!
}
func save(_ image: CGImage, _ path: String) throws {
    let url = root.appendingPathComponent(path)
    try fm.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    let dest = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(dest, image, nil)
    precondition(CGImageDestinationFinalize(dest), "Cannot save PNG")
}
let ios = render(1024, opaque: true)
try save(ios, "apps/Zhuangzi/Resources/Assets.xcassets/AppIcon.appiconset/icon_1024.png")
try save(ios, "Products/Zhuangzi/Store/Artwork/Brand/icon-1024.png")
try save(render(512, opaque: true), "Products/Zhuangzi/Store/Artwork/icon-512.png")
for (density, legacy, adaptive) in [("mdpi",48,108),("hdpi",72,162),("xhdpi",96,216),("xxhdpi",144,324),("xxxhdpi",192,432)] {
    let base = "android/apps/zhuangzi/src/main/res/mipmap-\(density)/"
    try save(render(legacy, opaque: true), base + "ic_launcher.png")
    try save(render(legacy, opaque: true, round: true), base + "ic_launcher_round.png")
    try save(render(adaptive, artworkScale: adaptiveScale, opaque: false), base + "ic_launcher_foreground.png")
    try save(render(adaptive, artworkScale: adaptiveScale, opaque: false, monochrome: true), base + "ic_launcher_monochrome.png")
}
// Small-size and mask preview without changing the source artwork.
let preview = context(840, opaque: true)
preview.setFillColor(CGColor(red: 0.95, green: 0.93, blue: 0.88, alpha: 1))
preview.fill(CGRect(x: 0, y: 0, width: 840, height: 840))
preview.draw(ios, in: CGRect(x: 50, y: 390, width: 350, height: 350))
// Simulate the actual 72dp circular viewport of the 108dp adaptive canvas.
let adaptivePreview = context(525)
adaptivePreview.setFillColor(black)
adaptivePreview.fill(CGRect(x: 0, y: 0, width: 525, height: 525))
adaptivePreview.draw(render(525, artworkScale: adaptiveScale, opaque: false), in: CGRect(x: 0, y: 0, width: 525, height: 525))
let visible = adaptivePreview.makeImage()!.cropping(to: CGRect(x: 87, y: 87, width: 350, height: 350))!
preview.saveGState()
preview.addEllipse(in: CGRect(x: 440, y: 390, width: 350, height: 350)); preview.clip()
preview.draw(visible, in: CGRect(x: 440, y: 390, width: 350, height: 350))
preview.restoreGState()
for (i,size) in [120,64,48,32].enumerated() {
    let x = 80 + i * 190
    preview.draw(render(size, opaque: true), in: CGRect(x: x, y: 185, width: size, height: size))
}
try save(preview.makeImage()!, "Products/Zhuangzi/Store/Artwork/Brand/icon-preview.png")
print("Exported one shared mark: iOS 1024, Play 512, Android five densities + adaptive/themed layers.")
