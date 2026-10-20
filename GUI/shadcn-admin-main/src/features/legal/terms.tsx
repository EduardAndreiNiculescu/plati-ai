import { Link } from '@tanstack/react-router'
import { Logo } from '@/assets/logo'

export function TermsOfService() {
  return (
    <div className='container max-w-3xl py-10'>
      <Link to='/sign-in' className='mb-6 flex items-center gap-2 text-muted-foreground hover:text-foreground'>
        <Logo className='size-6' />
        <span className='font-medium'>Plăți AI</span>
      </Link>

      <h1 className='mb-2 text-3xl font-bold tracking-tight'>Termeni și Condiții</h1>
      <p className='mb-8 text-sm text-muted-foreground'>Ultima actualizare: 3 iulie 2026</p>

      <div className='space-y-6 text-sm leading-relaxed text-muted-foreground'>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>1. Serviciul oferit</h2>
          <p>
            Plăți AI este o platformă SaaS de automatizare financiară pentru firme din România:
            extragere automată de facturi, gestiune de task-uri, calendar de cashflow, simulare
            fiscală și registru de casă virtual, accesibile din aplicația web și prin WhatsApp.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>2. Contul tău</h2>
          <p>
            Ești responsabil pentru confidențialitatea parolei contului și pentru toate
            activitățile care au loc sub contul tău. Firma asociată contului este verificată
            automat prin CUI la înregistrare, folosind serviciul public ANAF.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>3. Abonament și plăți</h2>
          <p>
            Accesul la funcționalitățile platformei se face pe bază de abonament lunar, procesat
            prin Stripe. Abonamentul se reînnoiește automat până la anulare din contul tău.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>4. Limitări de răspundere</h2>
          <p>
            Plăți AI folosește inteligență artificială pentru extragerea și categorisirea
            datelor financiare — recomandăm verificarea manuală a informațiilor critice
            (deductibilitate, sume, scadențe) înainte de raportarea fiscală oficială. Platforma
            nu înlocuiește un consultant fiscal autorizat.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>5. Încetarea contractului</h2>
          <p>
            Poți renunța la abonament oricând din setările contului. La cerere, datele tale pot
            fi exportate sau șterse conform Politicii de Confidențialitate.
          </p>
        </section>
      </div>
    </div>
  )
}
