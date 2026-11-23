@testable import ConformanceSendspinKitClient
import Foundation
import Network
import os
import SendspinKit
import Testing

private final class ReceiveSource: Sendable {
    private let pending = OSAllocatedUnfairLock<ConformanceWebSocketTransport.ReceiveHandler?>(initialState: nil)

    func receive(_ handler: @escaping ConformanceWebSocketTransport.ReceiveHandler) {
        pending.withLock { $0 = handler }
    }

    func deliver(_ data: Data, opcode: NWProtocolWebSocket.Opcode) {
        let handler = pending.withLock { value in
            let result = value
            value = nil
            return result
        }
        let context = NWConnection.ContentContext(
            identifier: "test",
            metadata: [NWProtocolWebSocket.Metadata(opcode: opcode)]
        )
        handler?(data, context, true, nil)
    }
}

@Test func receiptTimestampsPrecedeConsumerDelay() async throws {
    let source = ReceiveSource()
    let transport = ConformanceWebSocketTransport(receiveMessage: source.receive)
    await transport.startReceiving()
    let beforeDelivery = PresentationInstant.now
    source.deliver(Data("hello".utf8), opcode: .text)
    source.deliver(Data([1, 2, 3]), opcode: .binary)
    let afterDelivery = PresentationInstant.now
    try await Task.sleep(for: .milliseconds(40))
    let beforeConsumption = PresentationInstant.now
    guard case let .text(text, textTime) = await transport.nextFrame(),
          case let .binary(data, binaryTime) = await transport.nextFrame()
    else {
        Issue.record("Expected buffered text then binary frames")
        await transport.disconnect()
        return
    }
    #expect(text == "hello")
    #expect(data == Data([1, 2, 3]))
    #expect(textTime >= beforeDelivery)
    #expect(binaryTime >= textTime)
    #expect(binaryTime <= afterDelivery)
    #expect(textTime < beforeConsumption)
    #expect(binaryTime < beforeConsumption)
    await transport.disconnect()
}
