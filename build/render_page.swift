import PDFKit
import AppKit

// usage: render_page <pdf> <page-number> <scale> <out.png>
let args = CommandLine.arguments
let doc = PDFDocument(url: URL(fileURLWithPath: args[1]))!
let page = doc.page(at: Int(args[2])! - 1)!
let scale = CGFloat(Double(args[3])!)
let box = page.bounds(for: .mediaBox)
let width = Int(box.width * scale), height = Int(box.height * scale)
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: height, bitsPerSample: 8,
                           samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB,
                           bytesPerRow: 0, bitsPerPixel: 0)!
let context = NSGraphicsContext(bitmapImageRep: rep)!.cgContext
context.setFillColor(NSColor.white.cgColor)
context.fill(CGRect(x: 0, y: 0, width: width, height: height))
context.scaleBy(x: scale, y: scale)
page.draw(with: .mediaBox, to: context)
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[4]))
