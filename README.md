# ShortAI (100 % gratuit)
Site -> GitHub Actions -> vidéo IA (script, images, voix, sous-titres, musique) -> YouTube.

## Mise en place (une seule fois)
1. **Repo GitHub `shortai`** : pousse tout ce dossier sur la branche `main`. Mets des `.mp3` libres de droits dans `music/`.
2. **Clé Groq gratuite** (sans carte bancaire) : console.groq.com -> API Keys -> Create. (Gemini marche aussi en secours.)
3. **YouTube** : console.cloud.google.com -> active "YouTube Data API v3" -> écran de consentement OAuth (mets-le **"En production"**, sinon le token expire en 7 jours) -> Identifiants -> ID client OAuth type **Application de bureau** -> télécharge `client_secret.json` à côté de `get_token.py` -> `pip install google-auth-oauthlib` -> `python get_token.py` -> connecte ton compte.
4. **Secrets du repo** (Settings > Secrets > Actions) : `GROQ_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
5. **Vercel** : importe le repo. Variables d'environnement : `GH_REPO` (ex `tonpseudo/shortai`), `GH_TOKEN` (GitHub > Settings > Developer settings > fine-grained token, accès à ce repo, permission **Actions: Read and write**), `APP_PASSWORD` (ton mot de passe).
6. Ouvre ton site Vercel, choisis un thème, écris l'idée, clique. Vidéo postée en 5-10 min.

## Notes
- Sans les secrets YouTube, la vidéo est quand même générée (onglet Actions > artifact `video`).
- Vidéos privées au début tant que Google n'a pas validé l'appli : mets `PRIVACY=private` pour tester.
- Les vidéos sont marquées "contenu synthétique" (obligatoire sur YouTube pour l'IA réaliste).
