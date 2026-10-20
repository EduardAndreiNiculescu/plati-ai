import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/lib/api-client'
import {
  type CompanySearchResult,
  type FinancialYear,
  type MonitoredCompany,
  type StalkResponse,
  type TreasuryIban,
} from './types'

export function useCompanies() {
  return useQuery<MonitoredCompany[]>({
    queryKey: ['companies'],
    queryFn: async () => {
      const { data } = await apiClient.get<MonitoredCompany[]>('/api/v1/companies')
      return data
    },
  })
}

export function useOnboardCompany() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (cui: string) => {
      const { data } = await apiClient.post<MonitoredCompany>('/api/v1/companies/onboard', { cui })
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['companies'] }),
  })
}

export function useSearchCompanies(query: string) {
  return useQuery<CompanySearchResult[]>({
    queryKey: ['companies-search', query],
    queryFn: async () => {
      const { data } = await apiClient.get<CompanySearchResult[]>('/api/v1/companies/search', {
        params: { q: query },
      })
      return data
    },
    enabled: query.trim().length >= 2,
  })
}

export function useStalkCompany() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (cui: string) => {
      const { data } = await apiClient.post<StalkResponse>('/api/v1/companies/stalk', { cui })
      return data
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['companies'] }),
  })
}

export function useCompanyFinancials(companyId: string | null) {
  return useQuery<FinancialYear[]>({
    queryKey: ['company-financials', companyId],
    queryFn: async () => {
      const { data } = await apiClient.get<FinancialYear[]>(
        `/api/v1/companies/${companyId}/financials`
      )
      return data
    },
    enabled: Boolean(companyId),
  })
}

export function useTreasuryIban(query: string, treasury?: string) {
  return useQuery<TreasuryIban[]>({
    queryKey: ['treasury-iban', query, treasury],
    queryFn: async () => {
      const { data } = await apiClient.get<TreasuryIban[]>('/api/v1/companies/treasury-iban', {
        params: { q: query, treasury },
      })
      return data
    },
    enabled: query.trim().length >= 2,
  })
}
