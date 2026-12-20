import PDFKit
// usage: find <pdf> <page> <queries-file> <out.json>
let a = CommandLine.arguments
let doc = PDFDocument(url: URL(fileURLWithPath: a[1]))!
let pageIndex = Int(a[2])! - 1
let page = doc.page(at: pageIndex)!
let box = page.bounds(for: .mediaBox)
let queries = try! String(contentsOfFile: a[3], encoding: .utf8).split(separator: "\n").map(String.init)
var out: [String: [[Double]]] = [:]
for q in queries {
  var hits: [[Double]] = []
  for sel in doc.findString(q, withOptions: [.caseInsensitive]) {
    guard sel.pages.contains(page) else { continue }
    let r = sel.bounds(for: page)
    hits.append([Double((r.midX - box.minX)/box.width), Double(1 - (r.midY - box.minY)/box.height), Double(r.height/box.height)])
  }
  out[q] = hits
}
FileManager.default.createFile(atPath: a[4], contents: try! JSONSerialization.data(withJSONObject: out))
