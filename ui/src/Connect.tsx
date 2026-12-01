import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { fetchConnect } from "./api";
import { Button } from "./components/motion/button/base";
import { Card, CardContent, CardHeader, CardTitle } from "./components/motion/card";

const CALL_RECON_RULE = `Before you help with any release, deploy, merge to main or other production change, or answer
"how do we do X here", call the recon_consult tool and show its reply to the user as-is.
When the user answers Recon's questions, pass their answers to recon_reply with the check id.`;

function CodeBlock({ code, label }: { code: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  return (
    <div className="flex flex-col gap-1">
      {label && <p className="text-xs text-muted-foreground">{label}</p>}
      <div className="relative">
        <pre className="overflow-x-auto rounded-lg border border-border bg-muted p-3 pr-20 font-mono text-xs leading-relaxed whitespace-pre">{code}</pre>
        <Button size="sm" variant="outline" className="absolute top-2 right-2" onClick={copy}>{copied ? "Copied" : "Copy"}</Button>
      </div>
    </div>
  );
}

function Step({ n, title, children }: { n: number; title: string; children: React.ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle as="h3" className="flex items-center gap-2 text-base">
          <span className="flex size-6 items-center justify-center rounded-full bg-primary text-xs text-primary-foreground">{n}</span>
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent className="flex min-w-0 flex-col gap-3 text-sm [&_p_code]:break-all">{children}</CardContent>
    </Card>
  );
}

export function Connect() {
  const { data, error, isLoading } = useQuery({ queryKey: ["connect"], queryFn: fetchConnect });
  if (isLoading) return <p className="text-sm text-muted-foreground">Loading…</p>;
  if (error || !data) return <p className="text-sm text-danger">Can't reach Recon. Start it with <code>recon ui</code>.</p>;

  // Everything comes from the public repo: no local paths, so the same snippet works on every machine.
  const source = `git+https://github.com/${data.repo}#subdirectory=${data.package_subdir}`;
  const args = ["--from", source, "recon", "mcp"];
  const jsonConfig = JSON.stringify({ mcpServers: { [data.server_name]: { command: "uvx", args } } }, null, 2);
  const claudeMcpAdd = `claude mcp add ${data.server_name} --scope user -- uvx ${args.join(" ")}`;
  const codexToml = [`[mcp_servers.${data.server_name}]`, `command = "uvx"`, `args = [${args.map((a) => JSON.stringify(a)).join(", ")}]`].join("\n");
  const pluginInstall = `/plugin install ${data.plugin} --marketplace ${data.repo}`;
  const pluginInstallOld = `/plugin marketplace add ${data.repo}\n/plugin install ${data.plugin}@${data.marketplace}`;
  // Project rules are per repository: a team commits this in its own repo, so it never leaks into other projects.
  const projectSettings = JSON.stringify({ env: { RECON_PROJECT: data.projects[0] ?? "your-project" } }, null, 2);
  const placeholder = data.repo.includes("<");

  return (
    <div className="flex max-w-4xl flex-col gap-4">
      <div>
        <h2 className="text-lg font-semibold">Connect Recon to your AI tool</h2>
        <p className="text-sm text-muted-foreground">
          Recon is an MCP server any Northwind employee can plug into their AI tool. It installs straight from the repo with{" "}
          <code>uvx</code>, with no clone and no paths to edit, and gives your tool the{" "}
          {data.tools.map((t, i) => <span key={t}>{i > 0 && " and "}<code>{t}</code></span>)} tools.
        </p>
      </div>

      {placeholder && (
        <p className="rounded-lg border border-warning bg-warning/15 px-3 py-2 text-sm">
          The repo is still a placeholder (<code>{data.repo}</code>). Set <code>REPO</code> in <code>recon/config.py</code> (or <code>RECON_REPO</code>) before publishing.
        </p>
      )}

      <Step n={1} title="What you need">
        <ul className="list-disc space-y-1 pl-5">
          <li><b>uv</b> (<a className="underline" href="https://docs.astral.sh/uv/getting-started/installation/" target="_blank" rel="noreferrer">install</a>). It fetches Recon and the right Python for you.</li>
          <li><b>Claude Code</b>, logged in. Recon is built around it: Recon's own LLM runs on your Claude subscription through the <code>claude</code> CLI. Without it, Recon still works in code-only mode, with the same rule checks and the policy page's own wording.</li>
        </ul>
      </Step>

      <Step n={2} title="Install">
        <p className="font-medium">Claude Code plugin (recommended)</p>
        <p className="text-muted-foreground">
          Adds the MCP server, a skill that tells Claude when to consult Recon, and a reminder whenever a prompt sounds like a release. Run inside Claude Code:
        </p>
        <CodeBlock code={pluginInstall} />
        <CodeBlock label="Older Claude Code versions:" code={pluginInstallOld} />

        <p className="pt-2 font-medium">Claude Code, MCP server only</p>
        <CodeBlock code={claudeMcpAdd} />

        <p className="pt-2 font-medium">Codex</p>
        <CodeBlock label="Add to ~/.codex/config.toml:" code={codexToml} />

        <p className="pt-2 font-medium">Cursor, Claude Desktop, VS Code and any other MCP client</p>
        <p className="text-muted-foreground">
          Cursor: <code>~/.cursor/mcp.json</code>. Claude Desktop: Settings → Developer → Edit Config. Merge this in and restart the app:
        </p>
        <CodeBlock code={jsonConfig} />
      </Step>

      <Step n={3} title="Make your AI call Recon">
        <p className="text-muted-foreground">
          The Claude Code plugin does this for you. For any other setup, add this to your project rules (<code>CLAUDE.md</code>, <code>AGENTS.md</code>, <code>.cursor/rules</code>) or custom instructions:
        </p>
        <CodeBlock code={CALL_RECON_RULE} />
      </Step>

      <Step n={4} title="Check it works">
        <p>In Claude Code, run <code>/mcp</code>: <code>recon</code> should show as connected. Then ask:</p>
        <CodeBlock code="How do I release my billing fix on Friday?" />
        <p className="text-muted-foreground">You get Recon's WARN reply with the Friday sign-off rule. To see your checks in this screen on your own machine:</p>
        <CodeBlock code={`uvx --from ${source} recon ui`} />
      </Step>

      {data.projects.length > 0 && (
        <Step n={5} title="Team project rules (optional, set once per repo)">
          <p className="text-muted-foreground">
            Some teams add their own rules on top of company policy (projects here: {data.projects.join(", ")}). Turn them on only in that
            team's repository, so they never apply to your other work. For Claude Code, commit this as <code>.claude/settings.json</code> in the team's repo:
          </p>
          <CodeBlock code={projectSettings} />
          <p className="text-muted-foreground">In other tools, your AI can pass <code>project</code> when it calls <code>recon_consult</code>.</p>
        </Step>
      )}
    </div>
  );
}
