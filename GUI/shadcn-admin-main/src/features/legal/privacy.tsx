import { Link } from '@tanstack/react-router'
import { Logo } from '@/assets/logo'

export function PrivacyPolicy() {
  return (
    <div className='container max-w-3xl py-10'>
      <Link to='/sign-in' className='mb-6 flex items-center gap-2 text-muted-foreground hover:text-foreground'>
        <Logo className='size-6' />
        <span className='font-medium'>Plăți AI</span>
      </Link>

      <h1 className='mb-2 text-3xl font-bold tracking-tight'>Politica de Confidențialitate</h1>
      <p className='mb-8 text-sm text-muted-foreground'>Ultima actualizare: 3 iulie 2026</p>

      <div className='space-y-6 text-sm leading-relaxed text-muted-foreground'>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>1. Ce date colectăm</h2>
          <p>
            Plăți AI colectează datele minime necesare pentru funcționarea serviciului: numele și
            CUI-ul firmei tale (preluate automat de la ANAF la înregistrare), adresa de email,
            numărul de WhatsApp folosit pentru integrare, facturile și documentele financiare pe
            care le procesezi prin platformă, precum și mișcările de casă raportate.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>2. Cum folosim datele</h2>
          <p>
            Datele sunt folosite exclusiv pentru a oferi funcționalitățile platformei: extragerea
            automată a facturilor, gestiunea task-urilor, calculul indicatorilor fiscali și
            generarea rapoartelor. Nu vindem și nu închiriem datele tale către terți.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>3. Servicii terțe folosite</h2>
          <p>
            Pentru procesarea documentelor folosim Google Gemini (extragere date din facturi),
            pentru facturare Oblio, pentru mesagerie WhatsApp/Twilio, pentru plăți Stripe, iar
            pentru verificarea firmelor, serviciul public al ANAF. Fiecare dintre acești
            furnizori procesează datele strict în scopul funcției pentru care sunt integrați.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>4. Drepturile tale (GDPR)</h2>
          <p>
            Ai dreptul de a solicita accesul, rectificarea sau ștergerea datelor tale, precum și
            portabilitatea acestora. Poți exercita aceste drepturi contactându-ne la adresa de
            suport indicată în aplicație.
          </p>
        </section>
        <section>
          <h2 className='mb-2 text-lg font-semibold text-foreground'>5. Securitate</h2>
          <p>
            Parolele sunt stocate criptat (bcrypt), iar accesul la API este protejat prin
            token-uri JWT cu expirare. Datele sensibile din integrări (chei API terți) sunt
            criptate în baza de date.
          </p>
        </section>
      </div>
    </div>
  )
}
