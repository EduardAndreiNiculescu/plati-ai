import { ContentSection } from '../components/content-section'
import { BillingForm } from './billing-form'

export function SettingsBilling() {
  return (
    <ContentSection
      title='Facturare'
      desc='Gestionează abonamentul Plăți AI și metoda de plată.'
    >
      <BillingForm />
    </ContentSection>
  )
}
