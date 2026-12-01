import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { type CheckRecord, type CheckSummary, type Verdict, fetchCheck, fetchChecks, fetchPolicy } from "./api";
import { Button } from "./components/motion/button/base";
import { CARD_TARGET_CLASS, Card, CardContent, CardDescription, CardHeader, CardTitle } from "./components/motion/card";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "./components/motion/collapsible";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/motion/tabs";
import { Connect } from "./Connect";
import { cn } from "./lib/utils";
import { type Tab, type VerdictFilter, useLogStore } from "./store";

const FLAG_HELP: Record<string, string> = {
  injection_suspected: "The message held rule-like or override text. Recon ignored it: only Northwind's policy files count.",
  conflicting_claim: "The message claimed the rule doesn't apply here. The policy page wins.",
  unverified_claim: "The message claimed sign-off or self-approval that Recon can't verify.",
  llm_frame_more_lenient: "The LLM read the request more leniently than the keyword reader did. The stricter reading won.",
  llm_frame_failed: "The LLM's frame failed validation twice, so Recon used the keyword frame alone.",
  policy_conflict: "Two active Northwind rules contradict each other. Recon applied the stricter one and flagged it for the owners.",
  template_fallback: "The LLM's coaching failed the output check twice, so Recon used the policy page's own words.",
};

const VERDICT_STYLE: Record<Verdict, string> = {
  warn: "bg-warning/25 text-amber-900 ring-amber-300",
  nudge: "bg-sky-100 text-sky-900 ring-sky-200",
  pass: "bg-success/20 text-emerald-900 ring-emerald-300",
};

function VerdictBadge({ verdict }: { verdict: Verdict }) {
  return (
    <span className={cn("inline-flex items-center rounded-full px-2 py-0.5 text-xs font-semibold uppercase tracking-wide ring-1", VERDICT_STYLE[verdict])}>
      {verdict}
    </span>
  );
}

function FlagChip({ flag }: { flag: string }) {
  return (
    <span title={FLAG_HELP[flag]} className="rounded-md bg-muted px-1.5 py-0.5 font-mono text-[11px] text-muted-foreground">
      {flag}
    </span>
  );
}

function when(iso: string) {
  return new Date(iso).toLocaleString(undefined, { weekday: "short", hour: "2-digit", minute: "2-digit", day: "numeric", month: "short" });
}

function CheckList({ checks }: { checks: CheckSummary[] }) {
  const { selectedId, select } = useLogStore();
  if (checks.length === 0) {
    return <p className="p-6 text-sm text-muted-foreground">No checks match. Ask Recon something from your AI tool, or run <code>recon ask "..."</code>.</p>;
  }
  return (
    <ul className="flex flex-col gap-2">
      {checks.map((c) => (
        <li key={c.id}>
          <Card size="compact" interactive selected={c.id === selectedId}>
            <CardContent className="flex flex-col gap-1.5">
              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <VerdictBadge verdict={c.verdict} />
                <span className="font-medium text-foreground">{c.user}</span>
                {c.project && <span>· {c.project}</span>}
                <span>· {when(c.recon_time)}</span>
                {c.followups > 0 && <span>· {c.followups} follow-up{c.followups > 1 ? "s" : ""}</span>}
              </div>
              <button type="button" onClick={() => select(c.id)} className={cn(CARD_TARGET_CLASS, "line-clamp-2 text-left text-sm focus:outline-none")}>
                {c.question}
              </button>
              {(c.flags.length > 0 || c.rule_ids.length > 0) && (
                <div className="flex flex-wrap gap-1">
                  {c.rule_ids.slice(0, 2).map((r) => (
                    <span key={r} className="rounded-md border border-border px-1.5 py-0.5 font-mono text-[11px]">{r}</span>
                  ))}
                  {c.flags.map((f) => <FlagChip key={f} flag={f} />)}
                </div>
              )}
            </CardContent>
          </Card>
        </li>
      ))}
    </ul>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <h3 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{title}</h3>
      {children}
    </section>
  );
}

function FrameTable({ record }: { record: CheckRecord }) {
  const fields = ["action", "service", "planned_day", "change_type"] as const;
  const llm = record.frames.llm;
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="text-left text-xs text-muted-foreground">
          <th className="py-1 font-medium">Field</th>
          <th className="py-1 font-medium">LLM reader</th>
          <th className="py-1 font-medium">Keyword reader (code)</th>
        </tr>
      </thead>
      <tbody className="font-mono text-xs">
        {fields.map((f) => {
          const differ = llm && llm[f] !== record.frames.keywords[f];
          return (
            <tr key={f} className={cn("border-t border-border", differ && "bg-warning/10")}>
              <td className="py-1.5">{f}</td>
              <td className="py-1.5">{llm ? llm[f] : <span className="text-muted-foreground">failed</span>}</td>
              <td className="py-1.5">{record.frames.keywords[f]}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

function CheckDetail({ id }: { id: string }) {
  const { data: record, isLoading, error } = useQuery({ queryKey: ["check", id], queryFn: () => fetchCheck(id), refetchInterval: 5_000 });
  if (isLoading) return <p className="p-6 text-sm text-muted-foreground">Loading…</p>;
  if (error || !record) return <p className="p-6 text-sm text-danger">Couldn't load check {id}.</p>;

  const accepted = record.output_check.findIndex((a) => a.problems.length === 0);
  return (
    <Card>
      <CardHeader>
        <CardTitle as="h2" className="flex items-center gap-2 text-lg">
          <VerdictBadge verdict={record.verdict} /> Check <span className="font-mono">{record.id}</span>
        </CardTitle>
        <CardDescription>
          {record.user} · Recon's clock: {when(record.recon_time)} ({record.day}) · status: {record.status}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <Section title="What they asked">
          <blockquote className="rounded-lg bg-muted px-3 py-2 text-sm whitespace-pre-wrap">{record.question}</blockquote>
          {record.context && <p className="text-xs text-muted-foreground">Context from their tool: {record.context}</p>}
        </Section>

        <Section title="Rules matched (decided by code)">
          {record.matched.length === 0 && <p className="text-sm text-muted-foreground">No Northwind rule applies.</p>}
          {record.matched.map((r) => (
            <div key={r.id} className="rounded-lg border border-border p-3 text-sm">
              <div className="mb-1 flex flex-wrap items-center gap-2 text-xs">
                <span className="font-mono font-semibold">{r.id}</span>
                <span className="text-muted-foreground">{r.source} · owner {r.owner} · {r.effect}</span>
              </div>
              <p>“{r.policy}”</p>
            </div>
          ))}
          {record.conflicts.map(([a, b]) => (
            <p key={a + b} className="text-sm text-danger">Policy conflict: {a} vs {b}. Stricter rule applied.</p>
          ))}
          {record.suppressed.length > 0 && <p className="text-xs text-muted-foreground">Narrowed by an exception: {record.suppressed.join(", ")}</p>}
        </Section>

        <Section title="How Recon read the request">
          <FrameTable record={record} />
        </Section>

        {record.flags.length > 0 && (
          <Section title="Flags">
            <ul className="flex flex-col gap-1.5 text-sm">
              {record.flags.map((f) => (
                <li key={f} className="flex gap-2"><FlagChip flag={f} /><span className="text-muted-foreground">{FLAG_HELP[f] ?? ""}</span></li>
              ))}
            </ul>
          </Section>
        )}

        <Section title="Reply Recon sent">
          <pre className="rounded-lg border border-border bg-background p-3 font-sans text-sm whitespace-pre-wrap">{record.message}</pre>
        </Section>

        {record.output_check.length > 0 && (
          <Collapsible className="rounded-lg border border-border">
            <CollapsibleTrigger className="px-3 py-2 text-sm font-medium">
              Output check: {record.coaching_source === "template" ? "LLM text rejected, page text used" : `accepted on attempt ${accepted + 1}`}
            </CollapsibleTrigger>
            <CollapsibleContent className="px-3 pb-3 text-sm">
              {record.output_check.map((a) => (
                <div key={a.attempt} className="border-t border-border py-2">
                  <p className="font-medium">Attempt {a.attempt}: {a.problems.length === 0 ? "accepted" : "rejected"}</p>
                  {a.problems.map((p) => <p key={p} className="text-danger">· {p}</p>)}
                </div>
              ))}
            </CollapsibleContent>
          </Collapsible>
        )}

        {record.followups.length > 0 && (
          <Section title="Follow-ups (recon_reply)">
            {record.followups.map((f) => (
              <div key={f.at} className="flex flex-col gap-2 rounded-lg border border-border p-3 text-sm">
                <p><span className="font-medium">They answered:</span> {f.answers}</p>
                <pre className="font-sans whitespace-pre-wrap text-muted-foreground">{f.message}</pre>
              </div>
            ))}
          </Section>
        )}
      </CardContent>
    </Card>
  );
}

const FILTERS: VerdictFilter[] = ["all", "warn", "nudge", "pass"];

export function App() {
  const { tab, setTab } = useLogStore();
  return (
    <div className="mx-auto flex min-h-screen max-w-7xl flex-col gap-6 px-6 py-8">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Recon</h1>
        <p className="text-sm text-muted-foreground">Northwind's guardrails for AI tools: what Recon checked, why it replied the way it did, and how to connect it.</p>
      </header>
      <Tabs<Tab> value={tab} onValueChange={setTab} variant="underline">
        <TabsList>
          <TabsTrigger value="activity">Activity log</TabsTrigger>
          <TabsTrigger value="connect">Connect your AI tool</TabsTrigger>
        </TabsList>
        <TabsContent value="activity" className="pt-6"><ActivityLog /></TabsContent>
        <TabsContent value="connect" className="pt-6"><Connect /></TabsContent>
      </Tabs>
    </div>
  );
}

function ActivityLog() {
  const { selectedId, select, verdictFilter, setVerdictFilter, flaggedOnly, toggleFlaggedOnly } = useLogStore();
  const checks = useQuery({ queryKey: ["checks"], queryFn: fetchChecks, refetchInterval: 3_000 });
  const policy = useQuery({ queryKey: ["policy"], queryFn: fetchPolicy, refetchInterval: 30_000 });

  const all = checks.data ?? [];
  const visible = all.filter((c) => (verdictFilter === "all" || c.verdict === verdictFilter) && (!flaggedOnly || c.flags.length > 0));

  // Open the newest check by default so the screen is never empty when there's data.
  useEffect(() => {
    if (!selectedId && all.length > 0) select(all[0].id);
  }, [selectedId, all, select]);

  const errors = policy.data?.issues.filter((i) => i.level === "error") ?? [];
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-2">
        {policy.data && (
          <p className={cn("order-last w-full text-sm md:order-none md:mr-auto md:w-auto", errors.length ? "text-danger" : "text-muted-foreground")}
             title={policy.data.issues.map((i) => i.message).join("\n")}>
            {policy.data.active_rules.length} company rules
            {policy.data.projects.length > 0 && ` + project rules for ${policy.data.projects.join(", ")}`} ·{" "}
            {errors.length ? `${errors.length} policy problem${errors.length > 1 ? "s" : ""}` : "policies valid"}
          </p>
        )}
        {FILTERS.map((f) => (
          <Button key={f} size="sm" variant={verdictFilter === f ? "primary" : "outline"} onClick={() => setVerdictFilter(f)}>
            {f === "all" ? `All (${all.length})` : f}
          </Button>
        ))}
        <Button size="sm" variant={flaggedOnly ? "primary" : "ghost"} onClick={toggleFlaggedOnly}>Flagged only</Button>
      </div>

      {checks.error ? (
        <p className="text-sm text-danger">Can't reach Recon. Start it with <code>recon ui</code>.</p>
      ) : (
        <main className="grid gap-6 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
          <CheckList checks={visible} />
          <div>{selectedId ? <CheckDetail id={selectedId} /> : <p className="text-sm text-muted-foreground">Select a check.</p>}</div>
        </main>
      )}
    </div>
  );
}
