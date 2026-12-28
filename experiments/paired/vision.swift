import Foundation
import Vision

let folder = URL(fileURLWithPath:CommandLine.arguments[1])
let cases = try String(contentsOf:folder.appendingPathComponent("cases.tsv"), encoding:.utf8)
let request = VNDetectBarcodesRequest()
request.symbologies = [.qr]
var results = "file,status\n"
var errors = 0
for line in cases.split(separator:"\n") {
    let pair = line.split(separator:"\t",maxSplits:1).map(String.init)
    let status: String = autoreleasepool {
        do {
            try VNImageRequestHandler(url:folder.appendingPathComponent(pair[0]),options:[:]).perform([request])
            let hits = request.results ?? []
            if hits.isEmpty { return "0" }
            return hits.count == 1 && hits[0].payloadStringValue?.utf8.elementsEqual(pair[1].utf8) == true ? "1" : "X"
        } catch {
            errors += 1
            if errors <= 3 { print(error) }
            return "E"
        }
    }
    results += pair[0] + "," + status + "\n"
}
try results.write(toFile:"vision.csv",atomically:true,encoding:.utf8)
print(ProcessInfo.processInfo.operatingSystemVersionString, "Vision revision",request.revision,"errors",errors)
