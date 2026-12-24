// Netlify runs this on every verified (non-spam) form submission: the event name is the file name.
// It forwards the Clubhouse Tonight contact form to Brent's private Discord #forms channel, posted as the site's
// own bot name and icon. Every site's #forms card has the same layout (Brent, Dec 10, 2026; North Pole
// Picks is the model): title = emoji + what it's about, the message as the body, the other answers as
// Title Case fields (empty ones left out), footer "<site> <form> form · full copy in Netlify Forms".
// The webhook URL lives only in the Netlify env var DISCORD_FORMS_WEBHOOK, never in the repo. No webhook
// set = nothing posted, never an error, so the form keeps working and messages stay in Netlify Forms.

const TOPICS = {
  "Idea or feedback": "💡 Idea or feedback",
  "Schedule fix": "📅 Schedule fix",
  "Show or feature request": "📺 Show or feature request",
  "Something else": "✉️ Something else"
};

// Discord refuses a whole post when one part is too long: a field value over 1,024 characters, a description over 4,096,
// or more than 6,000 in one message's embeds. The alert is then lost (the message stays in Netlify Forms). Each answer is
// clipped to a sensible length first, and the description gets only what is left of the 6,000 (Dec 23, 2026, audit SEC-08).
const DISCORD = { field: 1024, description: 4096, total: 6000 };
const KEEP = { name: 100, email: 254, referrer: 300, message: 3000 };
const TIMEOUT_MS = 5000; // a function has 10 seconds in all; a Discord that never answers must not use them up
const FOOTER = "clubhousetonight.com contact form · full copy in Netlify Forms";

const clip = (v, n) => {
  const s = String(v ?? "").trim();
  return s.length > n ? s.slice(0, n - 1) + "…" : s;
};
// Discord reads Markdown in a card, so "[clubhousetonight.com](https://elsewhere)" in a message would show as a link whose
// real address is hidden. Every Markdown character a visitor typed is escaped, so the card shows exactly what was typed.
const md = (s) => s.replace(/[\\*_~`|>#[\]()<@]/g, "\\$&");
// Cut escaped text to n characters without leaving half an escape (a lone backslash) at the end.
const fit = (s, n) => {
  if (s.length <= n) return s;
  let t = s.slice(0, Math.max(n - 1, 0));
  if ((t.match(/\\+$/) || [""])[0].length % 2) t = t.slice(0, -1);
  return t + "…";
};
const said = (v, keep, max) => fit(md(clip(v, keep)), max);

function buildMessage(payload) {
  const d = payload?.data ?? {};
  const fields = [
    ["Name", d.name, KEEP.name],
    ["Reply to", d.email, KEEP.email],
    ["Sent from", d.referrer, KEEP.referrer]
  ]
    .filter(([, v]) => String(v ?? "").trim())
    .map(([name, v, keep]) => ({ name, value: said(v, keep, DISCORD.field), inline: false }));
  const title = clip(TOPICS[d.topic] || "✉️ New message", 256);
  const used = title.length + FOOTER.length + fields.reduce((n, f) => n + f.name.length + f.value.length, 0);
  return {
    username: "Clubhouse Tonight",
    avatar_url: "https://clubhousetonight.com/icon-512.png",
    allowed_mentions: { parse: [] }, // a message containing @everyone must not ping anyone
    embeds: [{
      title,
      description: said(d.message, KEEP.message, Math.min(DISCORD.description, DISCORD.total - used)) || "(no message)",
      color: 0x9b59b6,
      fields,
      footer: { text: FOOTER },
      timestamp: payload?.created_at || new Date().toISOString(),
    }],
  };
}

exports.buildMessage = buildMessage;
exports.handler = async (event) => {
  let payload;
  try {
    payload = JSON.parse(event.body || "{}").payload;
  } catch {
    return { statusCode: 200, body: "bad body, skipped" };
  }
  if (!payload || payload.form_name !== "contact") return { statusCode: 200, body: "not the contact form" };
  const hook = process.env.DISCORD_FORMS_WEBHOOK;
  if (!hook) return { statusCode: 200, body: "no webhook configured, skipped" };
  try {
    const res = await fetch(hook, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(buildMessage(payload)),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (!res.ok) console.error("Discord said", res.status, await res.text());
  } catch (err) {
    console.error("Discord post failed:", err && err.name); // never the webhook address
  }
  return { statusCode: 200, body: "ok" };
};
