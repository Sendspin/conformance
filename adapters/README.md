# Adapter Contract

Every implementation in the matrix is modeled as two CLIs:

- `server`: starts first, either discovers/connects to a target client or advertises its own endpoint for a client-initiated scenario, drives the requested protocol interaction, writes a JSON summary, exits `0` on success
- `client`: starts second, either listens for a server-initiated connection or discovers/connects to a server for a client-initiated scenario, participates in the requested protocol interaction, writes a JSON summary, exits `0` on success

Current checked-in adapters:

- `src/conformance/adapters/aiosendspin_server.py`: real Python server adapter
- `src/conformance/adapters/aiosendspin_client.py`: real Python client adapter
- `adapters/sendspin-dotnet/client/`: real `.NET` client adapter source for client-initiated PCM plus the server-initiated PCM, metadata, artwork, controller, FLAC, and OPUS scenarios
- `adapters/sendspin-go/`: Go client adapter source, kept but not currently built or tested
- `adapters/SendspinKit/client/`: real Swift client adapter source for client-initiated PCM plus the server-initiated PCM, metadata, artwork, controller, and FLAC scenarios
- `adapters/sendspin-js/client.mjs`: real Node.js client adapter for client-initiated PCM plus the server-initiated PCM, OPUS, metadata, and controller scenarios, driving the public `SendspinCore` SDK over an adapter-owned WebSocket. `adapters/sendspin-js/webcodecs-opus.mjs` provides the WebCodecs `AudioDecoder` the SDK needs for OPUS, which Node lacks
- `adapters/sendspin-cpp/client/`: real C++ client adapter source for the client- and server-initiated PCM, metadata, artwork and controller scenarios plus the server-initiated FLAC, OPUS, 24-bit PCM, legacy-unencrypted, protocol-baseline and audio-chunk-framing scenarios, built on the public `SendspinClient` API only. Its audio and protocol evidence comes from the library's message trace (`SendspinClientConfig::message_trace`, built with `SENDSPIN_ENABLE_MESSAGE_TRACE`), which reports each message's plaintext, inbound after decryption and outbound immediately before encryption, and for each player audio chunk the encoded audio it carried (`SendspinTracedMessage::audio_bytes`). Its PCM hash is computed from the traced chunk payloads, not from the library's player output; FLAC and OPUS are not decoded, so their decoded audio is not judged. It takes part as a player in the `client-initiated-state-format-*` scenarios too, then fails: sendspin-cpp has no public way to set the `client/state` player `format`
- `adapters/sendspin-rs/client/`: real Rust client adapter source for client-initiated PCM plus the server-initiated PCM, metadata, artwork, controller, and FLAC scenarios, and both `client-initiated-state-format-*` scenarios
- `adapters/sendspin-server-cpp/server/`: real C++ server adapter source for the client- and server-initiated PCM, 24-bit PCM, protocol-baseline, audio-chunk-framing, metadata, artwork and controller scenarios, the server-initiated FLAC and OPUS scenarios and both `client-initiated-state-format-*` scenarios, built on the public `SendspinServer` API only. All of its evidence comes from the library's message trace (`ServerConfig::trace` with `trace_writes`), which reports each message's plaintext, inbound after decryption and outbound immediately before encryption, and each completed write. The library encodes FLAC and OPUS itself (OPUS once the adapter sets `ServerConfig::enable_opus`), so its `sent_encoded_sha256` is taken over the audio of every traced audio chunk a completed write covered, after the 13-byte header, and the codec header hash comes from the `codec_header` of the `stream/start` it reports as `stream`
- `src/conformance/adapters/placeholder.py`: fail-fast placeholder for unsupported roles

Current placeholders in the matrix are modeled in `src/conformance/implementations.py` and fail immediately with a summary explaining why the role is unavailable for a scenario.

## Unverifiable results

Run the connection and scenario even when the SDK cannot expose all required
evidence. Keep `status: "ok"` for a completed adapter run. Use `null` for evidence
the SDK cannot expose: decoded `audio.received_pcm_sha256`, raw
`audio.received_chunk_frames`, or the baseline `protocol` block. Do not fabricate
evidence or skip the connection. Missing fields and malformed evidence remain
harness failures.

The runner can report `status: "unverifiable"` after both adapters finish. It still
checks the available protocol evidence. An observed violation, an adapter error
or a nonzero exit fails the case. PCM is also unverifiable when the negotiated
sample rate or channel count differs from the source, because a source hash
cannot verify resampled audio. Zero received audio chunks still fail.

## Initial activation

Every server adapter MUST report an `activation` field in its summary: the first
`server/activate` it sent, as it went on the wire, in the same `{"type": ..., "payload": ...}`
shape as `peer_hello`. Report `null` only when the server sent none. Never reconstruct it
from adapter arguments or SDK state.

The matrix draws a verdict from this field on every case: a case fails when it is `null`,
when its `activities` is not a list of unique values from `playback` and `pairing`, or when
it omits `active_roles`. Which activity sets and roles the matched PSK allows is not judged,
because no summary records which PSK matched. A summary with no `activation` field at all
is not judged, so omitting the field hides a server from this verdict rather than passing it.

## Group updates

Every server adapter MUST report a `group_updates` field in its summary: every
`group/update` it sent after its first `server/activate` on the connection, in order, each
as it went on the wire, in the same `{"type": ..., "payload": ...}` shape. Report an empty
list only when none followed, which includes a server that sent no `server/activate` for
one to follow. Never reconstruct an entry from adapter arguments or SDK state.

The matrix draws a verdict from this field on every case: a case fails when the list is
empty, or when in any entry `playback_state` is not `playing` or `stopped`, or `group_id`
or `group_name` is missing or not a string. A `group_id` that is not 43 base64url
characters also fails: the spec requires the client to close the connection.
How soon the first message followed the
`server/activate` is not judged: the spec says "promptly" and gives no bound, so one sent
at any point in the case counts. Whether a change to a field produced a further message is
not judged either. A summary with no `group_updates` list fails the case as a harness gap,
so an adapter that cannot observe the messages cannot pass by staying silent. A server
whose `activation` is `null` is left to that verdict.

## Availability trace

Every server adapter MUST report an `availability_trace` field in its summary: each
`client/state` it received and each `stream/start` it sent, in the order it observed them.

```json
[
  {"type": "client/state", "available": false},
  {"type": "client/state", "available": true},
  {"type": "stream/start", "phase": "sending", "roles": ["player"]},
  {"type": "stream/start", "phase": "sent", "roles": ["player"]}
]
```

- A `client/state` entry carries `available` as it arrived, and `null` when the message
  carried none. Record it when the message is read, before the implementation acts on it.
  Do not report a value the implementation derived, such as one it filled in from a legacy
  field.
- **Record every `stream/start` twice: `sending` before the frame is handed to the
  transport, and `sent` once it has certainly been written.** A `client/state` read while
  the frame is in flight belongs on neither side of it, so the two entries bracket the
  uncertainty. An adapter with no hook on the write takes a settle as the point the frame
  has gone out. `roles` names the role objects the message carried.
- Report `null` when the adapter cannot observe this ordering. Never report a trace
  reconstructed from what the implementation is expected to do.

The matrix draws a verdict from this field on every scenario that opens a player or
artwork stream. A `stream/start` passes when the latest `client/state` reported
`available: true` at any point between its `sending` and `sent` entries, so a pass means
no violation was witnessed, and a wider bracket witnesses less. Otherwise it fails the
case, described by the latest `client/state` received before `sending`: naming the server
when there was none or it reported `available: false`, and naming the client first when
it carried no boolean `available`.

A `null`, absent or unreadable trace fails the case as a harness gap, since the gate was
not witnessed either way. So does a `sent` entry with no `sending` before it, and a trace
in which no `stream/start` reached `sent`. A `sending` with no `sent` is a frame that never
went out and is not judged. Brackets do not nest.

The wait a server owes a newly activated role, for the `client/state` carrying that
role's object, is not judged: the trace records `available`, not which role objects each
`client/state` carried.

The sendspin-server-cpp server adapter, like the `aiosendspin` one, opens its stream only
once the client has reported `available: true`, because the library's timeline starts when
its input opens and a player that becomes available later joins at the playhead. Its
`stream/start` gate therefore follows a wait the adapter made. It records `sending` at the
library's trace entry for the `stream/start` and `sent` at the next write completion the
trace reports on that connection, which covers every message traced before it.

## Time exchange

Every server adapter MUST report a `time_exchange` field in its summary: each
`client/time` it received and each `server/time` it sent, in the order it observed them,
each as it went on the wire, in the same `{"type": ..., "payload": ...}` shape.

```json
[
  {"type": "client/time", "payload": {"client_transmitted": 1200}},
  {"type": "server/time", "payload": {"client_transmitted": 1200, "server_received": 88, "server_transmitted": 91}}
]
```

- Record a `client/time` when the message is read, with the payload as it arrived, before
  the implementation decodes or acts on it.
- Record a `server/time` once it has been written, and not at all when the write failed.
  An adapter with no hook on the write records it once the implementation has accepted it
  for sending.
- Add `{"type": "other-sent"}` where the server sent any other text message, placed where
  that send began, so that every `client/time` listed before it had been received by then.
  Record it only once the send has returned. One entry may stand for several sends with no
  `client/time` or `server/time` between them. An adapter that cannot observe other sends
  leaves these out.
- Report an empty list when the client sent no `client/time`, and `null` when the adapter
  cannot observe these messages. Never reconstruct an entry from adapter arguments or
  SDK state.

The matrix draws a verdict from this field on every case. A case fails when a
`server/time` omits `client_transmitted`, `server_received` or `server_transmitted` or
carries one that is not an integer, when its `client_transmitted` is not the value of a
`client/time` the server had received and not yet answered, or when its `server_received`
is later than its `server_transmitted`. The spec does not state that last rule: it follows
from both being readings of the server's monotonic clock, taken in that order.

The spec says "Once received, the server responds with a `server/time`", and attaches no
MUST or SHOULD to it. A case still fails on a `client/time` left unanswered, and its reason
says the spec states the response without marking it mandatory.

A `client/time` left unanswered fails the case only when the record shows the server went
on without answering it: it answered a `client/time` it received later, or an `other-sent`
entry follows it and a further `client/time` was received. No interval is measured,
because the spec gives no bound on the response. Two kinds are never judged:

- The last `client/time` received. A connection can close with it still unread, and a
  server shutting down may send what it had queued and close without answering.
- A `client/time` nothing was sent after, however many there are.

So a server interrupted by shutdown is not named. A server that answers none passes where
the client sent one `client/time`, where its adapter records no `other-sent` entries, or
where it sent no other text after the first.

The record shows that the server kept reading and sending, not that it had handled the
message. One case is still named without proof: a server that replies out of order and
never sent the earlier reply, as in `client/time` 1, `client/time` 2, `server/time` 2.
The spec does not define reply ordering.

A `client/time` whose `client_transmitted` is not an integer fails the case naming the
client. A case in which no `client/time` was sent gives the verdict nothing to judge. A
`null`, absent or unreadable `time_exchange` fails the case as a harness gap.

Not judged, each for want of evidence or of a rule:

- The timestamp values, against wall-clock time or anything else. The spec says they are
  "not necessarily based on epoch time".
- Whether `server_transmitted` was stamped as late as the spec requires. That needs the
  instant the frame left, which no summary carries.
- Whether the client's time filter converged. That is client state no message reports.

The sendspin-server-cpp server adapter places each `server/time` and `other-sent` entry at
the library's trace entry for that message, taken immediately before encryption, which is
also where `server_transmitted` is stamped, and keeps it only once a later write
completion on the connection shows it was written.

## Metadata scenario summary fields

The spec requires the first `server/state` sent for a role on a connection to
carry a past or present `timestamp` when the role object has one, so the client
is current before any scheduled update follows. The matrix checks that from two
fields, both optional: a case where either side is absent is not judged, because
an unreadable claim is not evidence against an implementation.

- **client**, `metadata.first_object_state`: `{"update_index": N,
  "timestamp_us": T}` for the first `server/state` that carried a metadata
  object. A state whose object is an explicit null carries no timestamp and so
  is passed over; `update_index` is the 1-based position among the states the
  client observed, which makes any skipped ones visible. `timestamp_us` is the
  object's `timestamp` as received, or `null` if it carried none — report the
  key only if the adapter reads the field, since `null` is taken to mean the
  server omitted it.
- **server**, `metadata.first_state_sent`: `{"timestamp_us": T, "bound_us": B}`
  for the first `server/state` the server sent carrying a metadata object with a
  timestamp. `timestamp_us` is the timestamp as it went out on the wire, and
  `bound_us` is a reading of the server's own clock. Both are in the server's
  clock domain, so they need no relation to any other implementation's clock.

  **Take the clock reading after the state is on the wire, never before.** The
  reading has to be an upper limit on when that frame was really sent, and only
  a later reading is sound: a reading taken before transmission calls a
  timestamp future when it was already past by the time it went out, and so
  fails a conformant server. A reading taken later can only make the check more
  permissive. A send call that merely queues the message has not sent it, so
  reading the clock when it returns is too early.

  Do not block waiting for the queue to drain. Observe the write where it
  happens and report nothing when it was not seen: the matrix judges nothing
  rather than failing the case, which keeps the adapter inside the case budget
  if the client goes away.

The matrix requires both sides to name the same `timestamp_us` before applying
the bound, so the two are known to describe the same state. If they differ,
nothing is judged.

The sendspin-server-cpp server adapter takes `bound_us` from the stamp of the
library's first write-completion trace entry after that state, which is
`now_us()` as the write was handed to the kernel.

## Applied server state evidence

`server/state` metadata and color objects can carry a future `timestamp`, at
which point the object only takes effect then; until it does, the object's wire
receipt and the client's current state are different things. Client adapters
that can observe both report them separately:

- `metadata.received` and `controller.received_state` describe the wire: the
  last object carried by a `server/state`, whether or not it has taken effect.
- `metadata.applied` and `controller.applied` describe the client's applied
  state: the snapshot a correct consumer displays or acts on, once the library
  has applied any scheduling. Controller objects always apply immediately, so
  for them the two can only differ in ordering, never in scheduling.

Both are normalized with the same shape as the existing fields. `applied` is
the last applied state the client observed before the connection ended, or
`null` when none was applied. No verdict reads these fields today: the matrix
scenarios only send immediately-effective state, where wire and applied
observations coincide. They exist so a client whose only observation lane is
raw receipt cannot pass as an applied-state consumer unnoticed, and so future
scenarios with scheduled state have somewhere to read from. A client that
triggers behavior from state — the controller scenarios' command — should do
so from applied state, never from wire receipt.

## Protocol evidence contract

Protocol scenarios are authoritative conformance tests, not audio-rendering tests. For
each requested protocol assertion, both adapters MUST add this evidence to their summary:

```json
{
  "protocol": {
    "spec_revision": "8c9577ea8719ad082d051ec13cc73ef15ed68948",
    "assertions": {
      "CORE-001": {
        "status": "passed",
        "events": [{"direction": "outbound", "message_type": "client/init"}]
      }
    }
  }
}
```

`events` is a compact, ordered protocol trace observed at the adapter/SDK boundary.
Record message direction, message type, transport/frame information, and only the
payload fields needed to establish the assertion. Do not record secrets, Noise keys,
PSKs, or decoded/rendered audio. An assertion that cannot be observed must be reported
as `failed` with a `detail` explaining the missing SDK hook; it must not be inferred
from successful playback.

The assertion identifiers and pinned specification revision are defined in
`src/conformance/protocol.py`. The initial `server-initiated-protocol-baseline-v1`
scenario exercises `CORE-001` through `CORE-004` and `PLAYER-001`. Existing
media-hash scenarios remain interoperability diagnostics during the migration; their
pass status does not establish protocol conformance.

## Format preference contract

The `client-initiated-state-format-*` scenarios judge the `format` field of the
`client/state` player object, so the evidence has to show which message carried the
preference. Each adapter adds its own block to its summary. The server's:

```json
{
  "format_preference": {
    "received": {"codec": "pcm", "sample_rate": 8000, "channels": 1, "bit_depth": 16}
  }
}
```

The server records the last `format` it received in a `client/state` player object,
or `null` when none arrived. A format requested through any other message must not be
recorded here.

The client's:

```json
{
  "renegotiation": {
    "requested": {"codec": "pcm", "sample_rate": 8000, "channels": 1, "bit_depth": 16},
    "initial_format": {"codec": "pcm", "sample_rate": 8000, "channels": 1, "bit_depth": 24},
    "final_format": {"codec": "pcm", "sample_rate": 8000, "channels": 1, "bit_depth": 16},
    "stream_start_count": 2
  }
}
```

The client records the format it preferred, the format the stream started in, the
format it changed to, and how many stream formats it was started in.

## Audio chunk framing contract

The `server-initiated-audio-chunk-framing` scenario judges the player audio chunk
header and the duration of each chunk. No adapter reports a header. Each reports the
audio frames as they crossed the transport, beside the size of the audio each one
carried, and the matrix takes a frame's header to be whatever it holds beyond that
audio. Every frame is judged by itself; nothing is judged from a total or an average.

A frame record is the frame's size, its first 13 bytes (the whole frame when it is
shorter), and the size of the audio payload it carried:

```json
{"byte_count": 413, "leading_hex": "040000005b0af3730d0003cd4b", "payload_byte_count": 400}
```

`payload_byte_count` has to be counted where the adapter holds that chunk's audio on
its own: the block it handed to the SDK, or the payload the SDK delivered. It is never
`byte_count` less a header size. Report `null` for a frame whose audio the adapter
cannot identify, and the case fails as a harness gap. Where the frame and the audio
are seen on different hooks, pair them by something both carry and report `null` when
it does not match; the `aiosendspin` adapters use the chunk timestamp, which the SDK
hands over with the audio and which the frame carries in bytes 1-8.
The sendspin-server-cpp adapter reports the count the library itself gives with each
traced audio chunk (`TracedMessage::audio_bytes`), counted from the audio frames it
packed into that chunk rather than from the message's size.
The sendspin-cpp adapter reports the count the library gives with each traced inbound
audio chunk (`SendspinTracedMessage::audio_bytes`). Unlike the server's, it is not
counted at runtime: it is the message's size less the fixed 13-byte offset at which the
library's player starts reading the audio, so the client-side header check confirms only
that fixed offset. The library traces an inbound message once reassembled, so a
fragmented audio chunk would read as one frame; no chunk in this scenario is large
enough to be fragmented.

The server's `audio` block adds:

```json
{
  "sent_chunk_frames": [
    {"byte_count": 413, "leading_hex": "040000005b0af3730d0003cd4b", "payload_byte_count": 400}
  ],
  "chunked_by": "implementation",
  "legacy_header_reason": null
}
```

- `sent_chunk_frames`: one record per binary frame handed to the transport during the
  stream, in order, taken where the frame is complete and before it is encrypted.
  Record every binary frame, not only those of type `4`; the matrix judges the type.
- `chunked_by`: `"implementation"` when the implementation decided where each chunk
  ends, `"adapter"` when the adapter cut the audio into chunks and handed each one over
  whole. Chunk duration is judged only for the former.
- `legacy_header_reason`: when the implementation deliberately framed the stream for
  an older peer, the reason in its own terms, otherwise `null`. It is appended to a
  header failure and never excuses one.

The client's `audio` block adds:

```json
{
  "received_chunk_frames": [
    {"byte_count": 413, "leading_hex": "040000005b0af3730d0003cd4b", "payload_byte_count": 400}
  ],
  "received_encoded_byte_count": 80000
}
```

- `received_chunk_frames`: one record per binary frame received during the stream, in
  order, taken after decryption and before the SDK parses anything off it.
- `received_encoded_byte_count`: the audio payload bytes the SDK delivered in total.

**Report `null` for frames the adapter cannot see.** An SDK that hands the adapter
parsed chunks has already consumed the header, and nothing the adapter holds
afterwards is a frame: not the chunk's timestamp, not a `send_ahead` the SDK exposes,
not a size rebuilt by adding a header length back on. Such a case is unverifiable
unless another check fails. Equal totals say nothing about any one frame. A
client reporting `null` still reports `received_encoded_byte_count` where it can,
because a total that differs from the audio the server's frames carried does show a
misread, and that is failed as the client's fault.

`send_ahead` needs no field. The matrix decodes it from `leading_hex` to show it, and
does not judge its saturation values: that needs the instant a frame was transmitted,
which no adapter can observe.
