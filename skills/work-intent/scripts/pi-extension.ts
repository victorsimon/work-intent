// Pi extension: injects the stored work intent before every user prompt.
// Pi's equivalent of Claude Code's UserPromptSubmit / Hermes' pre_llm_call hook.
// Register it in ~/.pi/agent/settings.json -> "extensions" (see references/wiring.md).
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { fileURLToPath } from "node:url";

const SCRIPT = fileURLToPath(new URL("./intent-context.py", import.meta.url));

export default function (pi: ExtensionAPI) {
  let firstTurn = true;
  pi.on("session_start", () => {
    firstTurn = true;
  });

  pi.on("before_agent_start", async (event, ctx) => {
    if (event.messageType !== "user") return;
    const args = [SCRIPT, ...(firstTurn ? ["--first-turn"] : [])];
    firstTurn = false;
    // pi.exec gives the script an empty stdin, so it takes the generic {"context": ...} path.
    const r = await pi.exec("python3", args, { cwd: ctx.cwd, timeout: 10_000 });
    if (r.code !== 0 || !r.stdout.trim()) return;
    try {
      const { context } = JSON.parse(r.stdout);
      if (context) return { message: { customType: "work-intent", content: context, display: false } };
    } catch {} // fail-open, like the script: a broken hook must never block the prompt
  });
}
