"""Pydantic schemas for financials, deal terms, debt tranches, and covenants."""

from __future__ import annotations

from pydantic import BaseModel, Field, computed_field


class BalanceSheet(BaseModel):
    """Standardized corporate balance sheet (in $ millions)."""

    # Assets
    cash: float = Field(..., ge=0.0)
    accounts_receivable: float = Field(0.0, ge=0.0)
    inventory: float = Field(0.0, ge=0.0)
    other_current_assets: float = Field(0.0, ge=0.0)
    net_ppe: float = Field(0.0, ge=0.0)
    intangibles: float = Field(0.0, ge=0.0)
    goodwill: float = Field(0.0, ge=0.0)
    other_noncurrent_assets: float = Field(0.0, ge=0.0)

    # Liabilities
    accounts_payable: float = Field(0.0, ge=0.0)
    accrued_liabilities: float = Field(0.0, ge=0.0)
    other_current_liabilities: float = Field(0.0, ge=0.0)
    revolver: float = Field(0.0, ge=0.0)
    term_debt: float = Field(0.0, ge=0.0)
    deferred_tax_liability: float = Field(0.0, ge=0.0)
    other_noncurrent_liabilities: float = Field(0.0, ge=0.0)

    # Equity
    common_equity: float

    @computed_field
    @property
    def total_current_assets(self) -> float:
        return (
            self.cash
            + self.accounts_receivable
            + self.inventory
            + self.other_current_assets
        )

    @computed_field
    @property
    def total_assets(self) -> float:
        return (
            self.total_current_assets
            + self.net_ppe
            + self.intangibles
            + self.goodwill
            + self.other_noncurrent_assets
        )

    @computed_field
    @property
    def total_current_liabilities(self) -> float:
        return (
            self.accounts_payable
            + self.accrued_liabilities
            + self.other_current_liabilities
        )

    @computed_field
    @property
    def total_debt(self) -> float:
        return self.revolver + self.term_debt

    @computed_field
    @property
    def total_liabilities(self) -> float:
        return (
            self.total_current_liabilities
            + self.total_debt
            + self.deferred_tax_liability
            + self.other_noncurrent_liabilities
        )

    @computed_field
    @property
    def total_liabilities_and_equity(self) -> float:
        return self.total_liabilities + self.common_equity

    @computed_field
    @property
    def balance_check(self) -> float:
        return self.total_assets - self.total_liabilities_and_equity

    @computed_field
    @property
    def net_working_capital(self) -> float:
        """Operating NWC excluding cash and debt."""
        op_ca = self.accounts_receivable + self.inventory + self.other_current_assets
        return op_ca - self.total_current_liabilities


class CompanyProfile(BaseModel):
    """Standalone operating profile and opening balance sheet ($ millions)."""

    name: str
    revenue: float = Field(..., gt=0.0)
    ebitda: float = Field(..., gt=0.0)
    da: float = Field(..., ge=0.0)
    existing_intang_amort: float = Field(0.0, ge=0.0)
    capex: float = Field(..., ge=0.0)
    tax_rate: float = Field(0.25, ge=0.0, le=0.50)
    interest_rate_existing_debt: float = Field(0.055, ge=0.0, le=0.25)
    shares_outstanding: float = Field(..., gt=0.0)
    share_price: float = Field(..., gt=0.0)
    revenue_growth: float = 0.05
    ebitda_margin: float | None = None
    balance_sheet: BalanceSheet

    @computed_field
    @property
    def implied_ebitda_margin(self) -> float:
        return self.ebitda_margin if self.ebitda_margin is not None else self.ebitda / self.revenue


class DealTerms(BaseModel):
    """Transaction structure, financing mix, and PPA assumptions ($ millions)."""

    purchase_equity_value: float = Field(..., gt=0.0)
    refinance_target_debt: bool = True
    cash_used_from_acquirer: float = Field(0.0, ge=0.0)
    new_term_debt: float = Field(0.0, ge=0.0)
    stock_issued_value: float = Field(0.0, ge=0.0)
    preferred_stock_issued: float = Field(0.0, ge=0.0)
    preferred_dividend_rate: float = Field(0.0, ge=0.0, le=0.25)
    advisory_fees: float = Field(0.0, ge=0.0)
    financing_fees: float = Field(0.0, ge=0.0)

    # PPA assumptions
    intangible_writeup_pct_of_excess: float = Field(0.30, ge=0.0, le=1.0)
    intangible_useful_life_yrs: int = Field(10, ge=1, le=30)
    ppa_tax_rate: float = Field(0.25, ge=0.0, le=0.50)

    # New debt terms
    new_debt_interest_rate: float = Field(0.075, ge=0.0, le=0.25)
    new_debt_amort_pct: float = Field(0.05, ge=0.0, le=1.0)


class SourcesAndUses(BaseModel):
    """Exact transaction Sources & Uses table ($ millions)."""

    acquirer_cash: float
    new_term_debt: float
    stock_issued: float
    preferred_stock_issued: float = 0.0

    purchase_target_equity: float
    refinance_target_debt: float
    advisory_fees: float
    financing_fees: float

    @computed_field
    @property
    def total_sources(self) -> float:
        return self.acquirer_cash + self.new_term_debt + self.stock_issued + self.preferred_stock_issued

    @computed_field
    @property
    def total_uses(self) -> float:
        return (
            self.purchase_target_equity
            + self.refinance_target_debt
            + self.advisory_fees
            + self.financing_fees
        )

    @computed_field
    @property
    def funding_gap(self) -> float:
        return self.total_sources - self.total_uses


class PPAResult(BaseModel):
    """Purchase Price Allocation schedule ($ millions)."""

    purchase_equity_value: float
    target_book_equity: float
    target_existing_goodwill_eliminated: float
    excess_purchase_price: float
    intangible_writeup: float
    deferred_tax_liability_created: float
    new_goodwill: float
    annual_writeup_amortization: float


class OpeningProFormaResult(BaseModel):
    """Combined Day-0 transaction output."""

    sources_and_uses: SourcesAndUses
    ppa: PPAResult
    pro_forma_balance_sheet: BalanceSheet
    new_shares_issued: float
    pro_forma_shares: float


class CovenantLimits(BaseModel):
    """Maintenance bank covenant thresholds and liquidity limits."""

    max_net_leverage: float = Field(3.50, gt=0.0)
    min_interest_coverage: float = Field(3.00, gt=0.0)
    revolver_capacity: float = Field(75.0, gt=0.0)


class OperatingAssumptions(BaseModel):
    """Multi-year operating, synergy, debt-waterfall, and stress assumptions."""

    horizon_years: int = Field(5, ge=1, le=10)
    run_rate_cost_synergies: float = Field(6.0, ge=0.0)
    synergy_phasing: tuple[float, ...] = (0.25, 0.75, 1.0, 1.0, 1.0)
    integration_costs_by_year: tuple[float, ...] = (4.0, 2.0, 0.0, 0.0, 0.0)

    # Financing & liquidity waterfall
    min_cash_balance: float = Field(20.0, ge=0.0)
    cash_interest_rate: float = Field(0.025, ge=0.0, le=0.15)
    revolver_interest_rate: float = Field(0.080, ge=0.0, le=0.25)
    existing_debt_amort_pct: float = Field(0.0, ge=0.0, le=1.0)
    cash_sweep_pct: float = Field(0.75, ge=0.0, le=1.0)
    financing_fee_amort_yrs: int = Field(5, ge=1, le=10)

    # Stress / scenario perturbation hooks (used by Monte Carlo in Step 3)
    target_revenue_churn_pct: float = Field(0.0, ge=-0.50, le=0.50)
    acquirer_growth_shock_bps: float = 0.0
    ebitda_margin_shock_bps: float = 0.0
    interest_rate_shock_bps: float = 0.0

    covenants: CovenantLimits = Field(default_factory=CovenantLimits)


class YearlyFinancials(BaseModel):
    """Full 3-statement snapshot, debt waterfall, and covenants for one forecast year."""

    year: int

    # Income Statement
    revenue: float
    adj_ebitda: float
    realized_synergies: float
    integration_costs: float
    gaap_ebitda: float
    base_da: float
    existing_intang_amort: float = 0.0
    ppa_amortization: float
    ebit: float
    cash_interest_expense: float
    interest_income: float
    net_cash_interest: float
    fin_fee_amortization: float
    ebt: float
    cash_taxes: float
    deferred_tax_benefit: float
    gaap_tax_expense: float
    net_income: float
    preferred_dividends: float = 0.0
    net_income_to_common: float = 0.0
    eps: float

    # Cash Flow Statement
    change_in_nwc: float
    cfo: float
    capex: float
    cfi: float
    free_cash_flow: float
    mandatory_debt_amort: float
    optional_cash_sweep: float
    revolver_draw_repay: float
    cff: float
    net_cash_change: float

    # Debt Tranches & Balance Sheet
    existing_term_debt: float
    new_term_debt: float
    balance_sheet: BalanceSheet
    circularity_iterations: int
    circularity_residual: float

    # Credit & Covenant Diagnostics
    net_debt: float
    net_leverage: float
    interest_coverage: float
    leverage_breach: bool
    coverage_breach: bool
    liquidity_breach: bool

    @computed_field
    @property
    def any_covenant_breach(self) -> bool:
        return self.leverage_breach or self.coverage_breach or self.liquidity_breach


class ProjectionResult(BaseModel):
    """Multi-year 3-statement projection container."""

    label: str
    shares_outstanding: float
    opening_balance_sheet: BalanceSheet
    years: list[YearlyFinancials]

    @computed_field
    @property
    def any_covenant_breach(self) -> bool:
        return any(y.any_covenant_breach for y in self.years)

    @computed_field
    @property
    def max_abs_balance_check(self) -> float:
        checks = [abs(self.opening_balance_sheet.balance_check)] + [
            abs(y.balance_sheet.balance_check) for y in self.years
        ]
        return max(checks)
