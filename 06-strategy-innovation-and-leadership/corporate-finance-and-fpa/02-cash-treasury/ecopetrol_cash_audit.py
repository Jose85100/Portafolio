"""FP&A real-case companion: Ecopetrol Group annual cash/financing bridge FY2023–25.

Scope: observed company financial results, not hypothetical enterprise inputs.
CFO/CFI/CFF/FX and cash balances manually transcribed from consolidated audited
FY2025 financial statements (cash flow statement, printed pages 8–9,
balance printed page 4). Monetary unit = COP billion (10**9 pesos;
"miles de millones"), as confirmed in financial note presentation and
issuer earnings reporting. No source PDF or personal data redistributed.
Primary source:
https://files.ecopetrol.com.co/web/esp/aga2026/estados-financieros-consolidados.pdf
Corroboration / different rounded-publication vintage:
https://files.ecopetrol.com.co/web/esp/resultados/2025/reporte-4t-2025.pdf#page=31
https://files.ecopetrol.com.co/web/esp/inversionista/resultados/reporte-4t-2024.pdf#page=8
The 4T2024 report contains some 2024 amounts that differ by 1 COP billion
(e.g. 45,128/14,055 versus audited 2025 comparative 45,127/14,054).
Use the single FY2025 audited reporting vintage throughout, never blend
rounded versions or assert this difference is necessarily a restatement.
Read source on 2026-12-22. The checksum below fingerprints the transcribed
subset, not original PDF bytes. Raw PDF was inspected, not archived.
Transcription checksum SHA256: 06f4c28a9e86b62cd997aef85fb18fc602c8929379c0c0e82791471a486523cd.
Manual data transcription, not automated EDGAR extraction. Public numbers
do not imply permission to redistribute the entire filing.

Case ownership: educational, independent reconstruction only; no claim
that José worked at Ecopetrol, took company decisions or had access to
internal budgets. This is descriptive annual historical reconciliation;
not real-time FP&A or 13-week cash planning, investment advice, prediction
or formal audit. Actual cash generation is not EBITDA or profit.

Verified Python 3.12.16, eight tests:
- 2025 opening 14,054 + CFO 33,342 - CFI outflow 17,912 - CFF
  outflow 17,365 - FX 1,425 = closing 10,694 COP billion.
- 2024→25 cash-delta deterioration 5,078: CFO -11,785, CFI +4,122,
  CFF +5,322, FX -2,737. Components are changes in aggregates, not
  causal attribution or an explanation of operating drivers.
- Coverage of selected PP&E, natural resources and intangible spend fell
  from 2.156x (2024) to 1.601x (2025). Residual after selected capital,
  cash interest and dividends: +1,108 to -7,401. Does not include all
  investing or financing flows and is NOT reported FCFF or free cash flow.
- With other observed 2025 flows held fixed, neutral annual CFO is 36,702
  (3,360 higher); a 20% hypothetical CFO decline leaves 4,026 of cash,
  a 50% decline produces a modeled financing shortfall of 5,977, NOT a
  historically observed negative cash balance. No dynamic management.
- Gross reported loans fell 119,965→109,200, yet net loan cashflow +3,210.
  The unexplained stock-flow residual -13,975 is not assigned to FX or
  other components without a separate full debt bridge. No WACC,
ROIC or ECL assumed. Consolidated balances are not cash of the parent alone.

Run from any directory: python3 ecopetrol_cash_audit.py --test
                        python3 ecopetrol_cash_audit.py --json
"""
from dataclasses import dataclass, asdict, replace
import argparse
import hashlib
import json
import math
import sys
import unittest


@dataclass(frozen=True)
class Flow:
    year: int
    opening: int
    cfo: int
    cfi: int
    cff: int
    fx: int
    reported_delta: int
    closing: int
    ppe: int
    natural: int
    intangibles: int
    interest: int
    dividends: int
    debt_raised: int
    debt_principal: int


# Signed statement flows except positive outflow amounts named interest,
# dividends, debt_principal and selected investments ppe/natural/intangibles.
FLOW = (
    Flow(2023,15401,19801,-20020,-355,-2491,-3065,12336,
         9350,13964,776,6582,5571,34035,21660),
    Flow(2024,12336,45127,-22034,-22687,1312,1718,14054,
         9521,10541,866,7526,15565,27155,26158),
    Flow(2025,14054,33342,-17912,-17365,-1425,-3360,10694,
         9773,10552,502,8199,11717,18402,15192),
)


@dataclass(frozen=True)
class Balance:
    year: int
    cash: int
    assets: int
    current_assets: int
    liabilities: int
    current_liabilities: int
    equity: int
    loans_current: int
    loans_noncurrent: int


BAL = (
    Balance(2024,14054,301344,60642,191368,39634,109976,11288,108677),
    Balance(2025,10694,284137,53445,174891,34514,109246,10080,99120),
)
# These few numerical facts are the portable transcribed subset, not a PDF.
# Canonical JSON deliberately has fixed order, separators and textual keys.
def fingerprint():
    payload=json.dumps({"flow":[asdict(r) for r in FLOW],
                        "balance":[asdict(r) for r in BAL]},
                       sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(payload).hexdigest()


def validate(flows=FLOW,balances=BAL):
    if not flows or len({r.year for r in flows})!=len(flows):
        raise ValueError("empty or duplicate cash period")
    for i,r in enumerate(flows):
        if any(type(v) is not int for v in asdict(r).values()):
            raise ValueError("missing, noninteger or unit violation")
        if min(r.opening,r.closing,r.ppe,r.natural,r.intangibles,r.interest,
               r.dividends,r.debt_raised,r.debt_principal)<0:
            raise ValueError("invalid stock or unsigned flow magnitude")
        if r.cfo+r.cfi+r.cff+r.fx != r.reported_delta or (
                r.opening+r.reported_delta != r.closing):
            raise ValueError("cash-flow identity fails")
        if i and (r.year!=flows[i-1].year+1 or r.opening!=flows[i-1].closing):
            raise ValueError("period continuity fails")
    if len({r.year for r in balances}) != len(balances):
        raise ValueError("duplicate balance period")
    dates={r.year:r for r in flows}
    for r in balances:
        if any(type(v) is not int or v<0 for v in asdict(r).values()):
            raise ValueError("invalid balance field")
        if r.assets!=r.liabilities+r.equity:
            raise ValueError("balance identity fails")
        if not 0<=r.cash<=r.current_assets<=r.assets or not (
                0<=r.loans_current<=r.current_liabilities<=r.liabilities):
            raise ValueError("balance components incompatible")
        if r.loans_noncurrent>r.liabilities-r.current_liabilities:
            raise ValueError("noncurrent loans incompatible")
        if r.year not in dates or dates[r.year].closing!=r.cash:
            raise ValueError("cash vs balance identity fails")
    return True


def cash_metrics(r):
    selected_capital_spend=r.ppe+r.natural+r.intangibles
    # Do not call it issuer capex or FCFF: excludes acquisition cash flows,
    # financial asset transactions and other CFI; interest is financing per
    # source, not CFO. Incomplete residual only to understand magnitudes.
    cash_after_selected=r.cfo-selected_capital_spend
    neutral_cfo=-(r.cfi+r.cff+r.fx)
    return dict(year=r.year,selected_capital_spend=selected_capital_spend,
                cfo_to_selected_spend=r.cfo/selected_capital_spend if selected_capital_spend else None,
                cash_after_selected_spend=cash_after_selected,
                cash_after_selected_spend_interest_dividends=(
                    cash_after_selected-r.interest-r.dividends),
                opening_cash=r.opening,closing_cash=r.closing,
                cash_delta=r.reported_delta,cfo_needed_for_unchanged_cash=neutral_cfo,
                neutral_cfo_gap=r.cfo-neutral_cfo,
                net_debt_cashflow=r.debt_raised-r.debt_principal)


def balance_metrics(r):
    gross_loans=r.loans_current+r.loans_noncurrent
    return dict(year=r.year,working_capital=r.current_assets-r.current_liabilities,
                current_ratio=r.current_assets/r.current_liabilities if r.current_liabilities else None,
                cash_ratio=r.cash/r.current_liabilities if r.current_liabilities else None,
                gross_loans=gross_loans,loans_less_cash=gross_loans-r.cash)


def bridge(a,b):
    parts={k:getattr(b,k)-getattr(a,k) for k in ("cfo","cfi","cff","fx")}
    difference=b.reported_delta-a.reported_delta
    if sum(parts.values())!=difference:
        raise AssertionError("bridge does not add to interannual delta")
    return {"from":a.year,"to":b.year,"components":parts,
            "net_change_difference":difference}


def sensitivity(r):
    # Pure mechanical CFO sensitivity holding observed CFI, CFF and FX
    # unchanged. Ex post stress, not forecast; ignores adaptive actions.
    return [{"cfo_multiplier":a,
             "closing_cash":r.opening+a*r.cfo+r.cfi+r.cff+r.fx}
            for a in (.5,.8,1.,1.2)]


def report():
    validate()
    b0,b1=BAL
    f=FLOW[-1]
    gross_change=(b1.loans_current+b1.loans_noncurrent
                  -b0.loans_current-b0.loans_noncurrent)
    return {"unit":"COP billion","transcription_sha256":fingerprint(),
            "cash_metrics":[cash_metrics(r) for r in FLOW],
            "balance_metrics":[balance_metrics(r) for r in BAL],
            "bridges":[bridge(a,b) for a,b in zip(FLOW,FLOW[1:])],
            "2025_sensitivity_not_forecast":sensitivity(f),
            "2025_loan_stock_change":gross_change,
            "2025_net_loan_cashflow":f.debt_raised-f.debt_principal,
            # Residual includes noncash, FX conversion, perimeter, amortization
            # etc. No allocation of unidentified residual to these components.
            "2025_unexplained_loan_stock_cash_residual":gross_change-(f.debt_raised-f.debt_principal)}


class Tests(unittest.TestCase):
    def test_identities(self):
        self.assertTrue(validate())
        self.assertEqual(fingerprint(),'06f4c28a9e86b62cd997aef85fb18fc602c8929379c0c0e82791471a486523cd')

    def test_reject_sign_and_rounding(self):
        for r in (replace(FLOW[0],interest=-1),replace(FLOW[0],closing=12337)):
            with self.assertRaises(ValueError): validate((r,*FLOW[1:]))

    def test_reject_mixing_vintages(self):
        with self.assertRaises(ValueError):
            validate(FLOW[:1]+(replace(FLOW[1],cfo=45128),)+FLOW[2:])
        with self.assertRaises(ValueError):
            validate(FLOW,BAL[:1]+(replace(BAL[1],cash=10695),))

    def test_balance_identity(self):
        with self.assertRaises(ValueError):
            validate(FLOW,(replace(BAL[0],assets=BAL[0].assets+1),BAL[1]))

    def test_bridge_exact(self):
        self.assertEqual(bridge(FLOW[1],FLOW[2])["components"],
                         {"cfo":-11785,"cfi":4122,"cff":5322,"fx":-2737})
        self.assertEqual(bridge(FLOW[1],FLOW[2])["net_change_difference"],-5078)

    def test_manual_cash_result(self):
        v=cash_metrics(FLOW[-1])
        self.assertEqual(v["selected_capital_spend"],20827)
        self.assertEqual(v["cash_after_selected_spend"],12515)
        self.assertEqual(v["cash_after_selected_spend_interest_dividends"],-7401)
        self.assertEqual(v["cfo_needed_for_unchanged_cash"],36702)

    def test_cfo_sensitivity(self):
        r=sensitivity(FLOW[-1])
        self.assertEqual(r[2]["closing_cash"],FLOW[-1].closing)
        self.assertTrue(all(a["closing_cash"]<b["closing_cash"] for a,b in zip(r,r[1:])))

    def test_loan_cash_vs_stock(self):
        r=report()
        self.assertEqual(r["2025_loan_stock_change"],-10765)
        self.assertEqual(r["2025_net_loan_cashflow"],3210)
        self.assertEqual(r["2025_unexplained_loan_stock_cash_residual"],-13975)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--test",action="store_true")
    mode.add_argument("--json",action="store_true")
    args=p.parse_args()
    if args.test:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    else:
        print(json.dumps(report(),indent=2))
