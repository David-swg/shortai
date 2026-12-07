module.exports = async (req, res) => {
  if (req.method !== "POST") return res.status(405).json({ error: "POST uniquement" });
  const { theme, idea, password } = req.body || {};
  if (password !== process.env.APP_PASSWORD) return res.status(401).json({ error: "Mot de passe incorrect" });
  if (!idea || idea.length > 500) return res.status(400).json({ error: "Idée invalide (500 caractères max)" });
  const r = await fetch(`https://api.github.com/repos/${process.env.GH_REPO}/actions/workflows/generate.yml/dispatches`, {
    method: "POST",
    headers: { Authorization: `Bearer ${process.env.GH_TOKEN}`, Accept: "application/vnd.github+json", "Content-Type": "application/json" },
    body: JSON.stringify({ ref: "main", inputs: { theme: String(theme || "Fruit 3D"), idea: String(idea) } }),
  });
  if (r.status !== 204) return res.status(500).json({ error: "GitHub a refusé : " + (await r.text()) });
  res.status(200).json({ ok: true });
};
