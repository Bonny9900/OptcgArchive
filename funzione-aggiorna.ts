// Edge Function "aggiorna": solo un amministratore può avviare lo script su GitHub.
import { createClient } from 'npm:@supabase/supabase-js@2'

const cors = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}
const reply = (status: number, message: string) =>
  new Response(JSON.stringify({ message }), { status, headers: { ...cors, 'Content-Type': 'application/json' } })

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return new Response('ok', { headers: cors })
  const key = JSON.parse(Deno.env.get('SUPABASE_PUBLISHABLE_KEYS')!)['default']
  const sb = createClient(Deno.env.get('SUPABASE_URL')!, key, {
    global: { headers: { Authorization: req.headers.get('Authorization') ?? '' } },
  })
  const { data: admin } = await sb.rpc('is_admin')
  if (admin !== true) return reply(403, 'Solo per amministratori')

  const res = await fetch(
    `https://api.github.com/repos/${Deno.env.get('GITHUB_REPO') ?? 'Bonny9900/OptcgArchive'}/actions/workflows/aggiorna.yml/dispatches`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${Deno.env.get('GITHUB_TOKEN')}`,
        Accept: 'application/vnd.github+json',
        'User-Agent': 'conta-carte',
      },
      body: JSON.stringify({ ref: 'main' }),
    },
  )
  return res.ok ? reply(200, 'Aggiornamento avviato') : reply(502, `GitHub ha risposto ${res.status}`)
})
