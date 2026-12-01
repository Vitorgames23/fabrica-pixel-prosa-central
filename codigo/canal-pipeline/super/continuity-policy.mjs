export function restartDecision({enabled,paused,running,ambiguous,busy,disk,scriptReady}) {
  if (paused) return "paused";
  if (running) return "already_running";
  if (ambiguous || !scriptReady || !Number.isFinite(disk) || disk < 2) return "hold";
  if (busy) return "hold_busy";
  return enabled ? "eligible_restart" : "report_only";
}
