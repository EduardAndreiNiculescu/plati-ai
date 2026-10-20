import { ContentSection } from '../components/content-section'
import { IntegrationsForm } from './integrations-form'

export function SettingsIntegrations() {
  return (
    <ContentSection
      title='Integrări'
      desc='Conectează Oblio și Banca Transilvania pentru automatizarea completă a fluxului financiar.'
    >
      <IntegrationsForm />
    </ContentSection>
  )
}
