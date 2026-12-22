# Conta carte: configurazione (una volta sola)

Password, token e chiave secret vanno inseriti solo nei siti indicati, mai in chat.

## 1. Supabase (supabase.com)
1. Crea l'account e un nuovo progetto.
2. SQL Editor: incolla tutto `setup.sql` e premi Run.
3. Authentication → Sign In / Providers: disattiva "Allow new users to sign up".
4. Authentication → Users → Add user: crea il tuo utente (spunta "Auto Confirm User").
5. Per diventare amministratore, nel SQL Editor esegui (con la tua email):

       insert into public.profili (id, ruolo)
       select id, 'admin' from auth.users where email = 'TUA@EMAIL'
       on conflict (id) do update set ruolo = 'admin';

6. Copia il "Project URL" e, da Project Settings → API Keys, la "Publishable key" e la "Secret key".

## 2. GitHub (github.com)
1. Crea il repository pubblico `conta-carte`.
2. Modifica `config.js` con Project URL e Publishable key (MAI la secret).
3. Carica `index.html`, `config.js`, `build.py`.
4. Add file → Create new file, nome `.github/workflows/aggiorna.yml`, incolla `aggiorna.yml`.
5. Settings → Secrets and variables → Actions → New repository secret:
   - `SUPABASE_URL` = Project URL
   - `SUPABASE_SECRET_KEY` = Secret key
6. Settings → Pages → Source: "Deploy from a branch", `main`, `/ (root)`.
7. Actions → Aggiorna carte → Run workflow. La prima volta può richiedere parecchi minuti.

## 3. Pulsante "Aggiorna carte"
1. Su GitHub: Settings (del profilo) → Developer settings → Fine-grained tokens → Generate.
   Solo il repository `conta-carte`, permesso "Actions: Read and write". Copia il token.
2. Su Supabase: Edge Functions → Deploy a new function → Via Editor.
   Nome `aggiorna`, incolla `funzione-aggiorna.ts`, pubblica.
3. Nelle impostazioni della funzione disattiva "Verify JWT with legacy secret"
   (il controllo dell'amministratore è già nel codice).
4. Edge Functions → Secrets:
   - `GITHUB_TOKEN` = il token
   - `GITHUB_REPO` = `Bonny9900/OptcgArchive`

## 4. Uso
Apri `https://bonny9900.github.io/OptcgArchive/` in Safari → Condividi → Aggiungi alla schermata Home.

Nuovi utenti: Authentication → Users → Add user. Sono utenti comuni finché non li rendi admin.

## Cartelle
Prima di ogni scansione scegli o crei la cartella, controlli il risultato e tocchi Salva.
Ogni utente vede solo le proprie cartelle, anche rispetto all'amministratore dell'app
(chi gestisce il progetto Supabase può comunque vedere i dati dal suo pannello).

## Da sapere
- L'archivio si aggiorna anche da solo ogni lunedì. GitHub può sospendere la programmazione
  se il repository resta fermo a lungo: in quel caso riattivala dalla scheda Actions.
- Il token GitHub ha una scadenza: se il pulsante smette di funzionare, creane uno nuovo.
- Se Supabase mette in pausa il progetto, riattivalo dal suo sito.
