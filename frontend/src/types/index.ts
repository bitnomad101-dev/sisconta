export interface User {
  id: number
  username: string
  email: string
  first_name: string
  last_name: string
  is_superuser: boolean
  companies: { id: number; name: string; role: string }[]
}

export interface Company {
  id: number
  name: string
  trade_name?: string
  code?: string
  address?: string
  municipality?: string
  province?: string
  phone?: string
  email?: string
  functional_currency?: number | null
  functional_currency_code?: string
  fiscal_regime?: string
  active?: boolean
}

export interface Account {
  id: number
  company: number
  code: string
  name: string
  account_type: 'ASSET' | 'LIABILITY' | 'EQUITY' | 'INCOME' | 'EXPENSE' | 'COST' | 'ORDER'
  nature: 'D' | 'C' | 'M'
  parent?: number | null
  parent_code?: string
  level?: number
  postable: boolean
  currency?: number | null
  currency_code?: string
  opening_balance?: string
  active: boolean
}

export interface JournalLine {
  id?: number
  account: number
  account_code?: string
  account_name?: string
  description?: string
  debit: string
  credit: string
  debit_cup?: string
  credit_cup?: string
  currency?: number | null
  currency_code?: string
  exchange_rate?: string
  contact?: number | null
  contact_name?: string
  cost_center?: string
  document?: string
}

export interface JournalEntry {
  id: number
  number: string
  date: string
  description: string
  reference?: string
  status: 'DRAFT' | 'POSTED' | 'VOID'
  source: string
  total_debit: string
  total_credit: string
  lines: JournalLine[]
}

export interface Contact {
  id: number
  company: number
  contact_type: 'CUSTOMER' | 'SUPPLIER' | 'BOTH' | 'OTHER'
  name: string
  tax_id?: string
  address?: string
  municipality?: string
  province?: string
  phone?: string
  email?: string
  currency?: number | null
  credit_days?: number
  active: boolean
}

export interface Product {
  id: number
  company: number
  code: string
  name: string
  description?: string
  product_type: 'GOOD' | 'SERVICE'
  unit: string
  sale_price: string
  purchase_price: string
  cost: string
  stock_quantity?: string
  tax_rate?: string
  inventory_account?: number | null
  purchase_account?: number | null
  income_account?: number | null
  cost_account?: number | null
  default_tax?: number | null
  controls_inventory: boolean
  min_stock: string
  active: boolean
}

export interface InvoiceLine {
  id?: number
  product?: number | null
  product_name?: string
  description: string
  quantity: string
  unit_price: string
  discount_pct: string
  tax?: number | null
  tax_name?: string
  subtotal?: string
  tax_amount?: string
  total?: string
}

export interface Invoice {
  id: number
  invoice_type: 'SALE' | 'PURCHASE'
  number: string
  contact: number
  contact_name: string
  date: string
  due_date?: string | null
  currency: number
  currency_code: string
  exchange_rate: string
  warehouse?: number | null
  status: 'DRAFT' | 'ISSUED' | 'PAID' | 'PARTIAL' | 'VOID'
  subtotal: string
  discount_total: string
  tax_total: string
  total: string
  amount_paid: string
  balance: string
  is_overdue: boolean
  notes?: string
  lines: InvoiceLine[]
}

export interface Tax {
  id: number
  company?: number | null
  code: string
  name: string
  tax_type: string
  rate: string
  base: string
  account?: number | null
  price_included: boolean
  active: boolean
}

export interface TaxScaleBracket {
  id: number
  lower_bound: string
  upper_bound?: string | null
  rate: string
}

export interface TaxScale {
  id: number
  name: string
  kind: 'MONTHLY' | 'ANNUAL'
  year?: number | null
  exempt_minimum: string
  brackets: TaxScaleBracket[]
}

export interface Employee {
  id: number
  company: number
  code?: string
  name: string
  tax_id?: string
  position?: string
  department?: string
  base_salary: string
  active: boolean
}

export interface PayrollLine {
  id: number
  employee_name: string
  base_salary: string
  days_worked: string
  gross: string
  iip: string
  special_ss: string
  other_deductions: string
  net: string
  employer_ss: string
  ift: string
}

export interface Payroll {
  id: number
  number: string
  month: number
  year: number
  date: string
  status: string
  gross_total: string
  deductions_total: string
  net_total: string
  employer_ss_total: string
  ift_total: string
  lines: PayrollLine[]
}

export interface FixedAsset {
  id: number
  code: string
  name: string
  category?: string
  acquisition_date: string
  acquisition_cost: string
  residual_value: string
  useful_life_years: number
  accumulated_depreciation: string
  book_value: string
  monthly_depreciation: string
  status: string
}

export interface BankAccount {
  id: number
  name: string
  bank_name: string
  number: string
  currency: number
  currency_code: string
  account?: number | null
  opening_balance: string
  balance: string
  active: boolean
}

export interface BankTransaction {
  id: number
  bank_account: number
  date: string
  description: string
  reference?: string
  transaction_type: string
  debit: string
  credit: string
  reconciled: boolean
}

export interface CryptoWallet {
  id: number
  name: string
  currency: number
  currency_code: string
  address?: string
  quantity: string
  average_cost: string
  book_value: string
  active: boolean
}

export interface CryptoTransaction {
  id: number
  wallet: number
  wallet_name: string
  currency_code: string
  date: string
  transaction_type: string
  quantity: string
  unit_price: string
  total_cup: string
  fee: string
  reference?: string
}

export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface TrialBalanceRow {
  code: string
  name: string
  type: string
  nature: string
  debit: string
  credit: string
  balance: string
}

export interface StatementItem {
  code: string
  name: string
  amount: string
}
