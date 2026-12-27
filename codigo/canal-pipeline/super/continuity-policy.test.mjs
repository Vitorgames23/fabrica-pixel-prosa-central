import {restartDecision} from "./continuity-policy.mjs";
import assert from "node:assert/strict";
const fixtures=[
  [
    {
      "enabled": true,
      "paused": true,
      "running": false,
      "ambiguous": false,
      "busy": false,
      "disk": 5,
      "scriptReady": true
    },
    "paused"
  ],
  [
    {
      "enabled": true,
      "paused": false,
      "running": true,
      "ambiguous": false,
      "busy": false,
      "disk": 5,
      "scriptReady": true
    },
    "already_running"
  ],
  [
    {
      "enabled": true,
      "paused": false,
      "running": false,
      "ambiguous": true,
      "busy": false,
      "disk": 5,
      "scriptReady": true
    },
    "hold"
  ],
  [
    {
      "enabled": true,
      "paused": false,
      "running": false,
      "ambiguous": false,
      "busy": false,
      "disk": 1,
      "scriptReady": true
    },
    "hold"
  ],
  [
    {
      "enabled": true,
      "paused": false,
      "running": false,
      "ambiguous": false,
      "busy": true,
      "disk": 5,
      "scriptReady": true
    },
    "hold_busy"
  ],
  [
    {
      "enabled": false,
      "paused": false,
      "running": false,
      "ambiguous": false,
      "busy": false,
      "disk": 5,
      "scriptReady": true
    },
    "report_only"
  ],
  [
    {
      "enabled": true,
      "paused": false,
      "running": false,
      "ambiguous": false,
      "busy": false,
      "disk": 5,
      "scriptReady": true
    },
    "eligible_restart"
  ],
  [
    {
      "enabled": true,
      "paused": false,
      "running": false,
      "ambiguous": false,
      "busy": false,
      "disk": 5,
      "scriptReady": false
    },
    "hold"
  ],
  [
    {
      "enabled": true,
      "paused": false,
      "running": false,
      "ambiguous": false,
      "busy": false,
      "disk": null,
      "scriptReady": true
    },
    "hold"
  ]
];
for(const [a,b] of fixtures) assert.equal(restartDecision(a),b);
console.log("PASS",fixtures.length,"continuity policy tests");
