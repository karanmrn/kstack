# Feature model example

An upload can start only when the input is valid. A cancelled upload ignores late completion. Keep event payloads and named guard or action implementations with the adapter for the source model.

## XState v5 configuration

```json
{
  "id": "upload",
  "initial": "ready",
  "states": {
    "ready": {
      "on": {
        "START": [
          { "guard": "hasValidFile", "target": "pending", "actions": "startUpload" },
          { "actions": "showFileError" }
        ]
      }
    },
    "pending": {
      "on": {
        "DONE": { "target": "complete" },
        "CANCEL": { "target": "cancelled", "actions": "abortUpload" }
      }
    },
    "complete": { "type": "final" },
    "cancelled": { "type": "final" }
  }
}
```

Bind the guard and action names with XState `setup({ guards, actions }).createMachine(config)`. Validate the config with the project's XState version. Supply typed event payloads in the TypeScript adapter. Use the JSON object's `type: "parallel"` for a parallel state and `type: "history"` for a history state. Set `history: "deep"` for deep history and `target` for the default child when needed.

For SCXML, use a namespaced `<scxml>` root and explicit `initial` attributes or `<initial>` elements. Encode guards with `cond` and actions as executable content. Use `<parallel>`, `<history type="shallow">` or `<history type="deep">`, and a default history transition where needed. Validate the document with the project's SCXML interpreter and replay the same traces. See the [W3C SCXML specification](https://www.w3.org/TR/scxml/).

## Mermaid view

```mermaid
stateDiagram-v2
    [*] --> ready
    ready --> pending : U1 START [hasValidFile] / startUpload
    ready --> ready : U2 START [otherwise] / showFileError (no re-entry)
    pending --> complete : U3 DONE
    pending --> cancelled : U4 CANCEL / abortUpload
    complete --> [*]
    cancelled --> [*]
```

U2 is a transition with no target. The diagram uses a loop to show the action and labels it to distinguish it from re-entry. Use composite states for nesting and `--` between parallel regions. Use a note for the source model's history target and fallback. Check the diagram in a [Mermaid state diagram renderer](https://mermaid.js.org/syntax/stateDiagram.html).

## Replay matrix

Each row starts in `ready`. Assert the state and effects after each event in the sequence.

| Coverage | Events | Expected result |
| --- | --- | --- |
| U1 | Valid START | `pending`. The upload starts once. |
| U2 | Invalid START | `ready`. The error appears. The upload does not start and entry actions do not repeat. |
| U3 | Valid START, DONE | `complete`. The upload succeeds. |
| U4 and ignored event | Valid START, CANCEL, DONE | `cancelled` after both events. The upload aborts once and late completion produces no success effect. |

Use a fake upload service to control when DONE arrives. To check the production boundary, repeat the cancellation test through the public UI or service entry point.
