"""Data loading, cleaning, merchant extraction, and ML-assisted categorization."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

try:
    import pdfplumber
except ImportError:
    pdfplumber = None


CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Food & Dining": [
        "zomato", "swiggy", "restaurant", "dominos", "pizza", "cafe", "coffee",
        "bakery", "tea", "hotel", "food", "biryani", "burger", "kfc", "mcdonald",
        "starbucks", "dhaba", "eats", "dining", "kitchen", "sweets", "juice",
        "canteen", "mess", "tiffin", "ice cream", "chaat", "bistro",
    ],
    "Groceries": [
        "zepto", "bigbasket", "blinkit", "instamart", "dmart", "reliance fresh",
        "supermarket", "kirana", "grocery", "grocer", "milk", "dairy", "fresh",
        "vegetables", "fruits", "provision", "general store", "mart",
    ],
    "Shopping": [
        "amazon", "flipkart", "myntra", "ajio", "meesho", "nykaa", "decathlon",
        "mall", "retail", "store", "fashion", "apparel", "electronics",
        "enterprises", "traders", "collection", "garments", "footwear",
    ],
    "Transport": [
        "uber", "ola", "rapido", "metro", "irctc", "railway", "petrol", "fuel",
        "fuels", "indian oil", "hpcl", "bpcl", "shell", "parking", "fastag",
        "toll", "cab", "auto", "airline", "indigo", "flight", "travels",
    ],
    "Bills & Utilities": [
        "airtel", "jio", "vodafone", "vi ", "electricity", "power", "water",
        "gas", "broadband", "wifi", "recharge", "bill", "dth", "tata power",
        "bescom", "postpaid", "prepaid", "mobile", "telecom",
    ],
    "Entertainment": [
        "netflix", "spotify", "prime", "hotstar", "youtube", "google play",
        "google pl", "bookmyshow", "pvr", "inox", "movie", "cinema", "steam",
        "gaming", "playstation", "apple",
    ],
    "Health & Medical": [
        "medical", "pharmacy", "pharma", "apollo", "1mg", "pharmeasy", "clinic",
        "hospital", "doctor", "medplus", "dental", "lab", "diagnostic", "health",
        "chemist", "medicos",
    ],
    "Education & Tech": [
        "udemy", "coursera", "cognifyz", "github", "openai", "aws", "cloud",
        "college", "school", "tuition", "university", "book", "course", "xerox",
        "stationery", "print",
    ],
    "Income & Refund": [
        "salary", "stipend", "dividend", "interest", "refund", "cashback",
        "reversal", "reimbursement",
    ],
    "Transfers & P2P": [
        "neft", "imps", "rtgs", "upi/p2a", "transfer",
    ],
}

_BANK_NOISE_TOKENS = {
    "UPI", "P2M", "P2A", "IMPS", "NEFT", "RTGS", "ECOM", "PUR", "POS", "ATM",
    "PAYMENT", "PAYMEN", "REMARK", "NA", "AXIS", "AXIS BANK", "HDFC",
    "HDFC BANK", "SBI", "STATE BANK OF INDIA", "ICICI", "ICICI BANK",
    "CANARA BANK", "YES BANK", "YES BANK LIMITED", "YES BANK LIMITED YBS",
    "KOTAK", "KOTAK MAHINDRA BANK", "PAYTM", "PHONEPE", "GPAY", "GOOGLE PAY",
    "AIRTEL PAYMENTS BANK", "BANK", "LIMITED",
}

_DATE_LINE_RE = re.compile(r"^(\d{2}[-/]\d{2}[-/]\d{2,4})\s+(.+)$")
_AMOUNT_TOKEN_RE = re.compile(r"^\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?$")


def _find_header_row(df_raw: pd.DataFrame) -> Optional[int]:
    """Locate the table header row in statements that have a metadata preamble."""
    header_markers = {
        "date", "tran date", "txn date", "particulars", "description",
        "narration", "debit", "credit", "amount",
    }
    for idx in range(min(30, len(df_raw))):
        row_vals = [str(v).strip().lower() for v in df_raw.iloc[idx].tolist() if pd.notna(v)]
        matches = sum(1 for val in row_vals if any(m in val for m in header_markers))
        if matches >= 2:
            return idx
    return None


def _extract_pdf_text_rows(pdf: object) -> pd.DataFrame:
    """Fallback parser for borderless PDF statements using line-by-line text extraction."""
    records: list[dict[str, str]] = []
    prev_balance: Optional[float] = None

    for page in pdf.pages:  # type: ignore[attr-defined]
        text = page.extract_text() or ""
        for raw_line in text.splitlines():
            line = re.sub(r"\s+", " ", raw_line).strip()
            match = _DATE_LINE_RE.match(line)
            if not match:
                continue

            date_str, rest = match.groups()
            tokens = rest.split(" ")
            trailing_nums: list[str] = []
            while tokens and _AMOUNT_TOKEN_RE.match(tokens[-1]):
                trailing_nums.insert(0, tokens.pop())

            if not trailing_nums:
                continue

            desc = " ".join(tokens).strip()
            vals = [float(n.replace(",", "")) for n in trailing_nums]

            # Heuristic for [Amount, Balance] or [Debit, Credit, Balance]
            debit, credit = "", ""
            if len(vals) >= 2:
                tx_amt = vals[-2]
                cur_bal = vals[-1]
                if prev_balance is not None and cur_bal > prev_balance:
                    credit = str(tx_amt)
                elif prev_balance is not None and cur_bal < prev_balance:
                    debit = str(tx_amt)
                else:
                    debit = str(tx_amt)
                prev_balance = cur_bal
            else:
                debit = str(vals[0])

            records.append(
                {
                    "Tran Date": date_str,
                    "Particulars": desc,
                    "Debit": debit,
                    "Credit": credit,
                }
            )

    if not records:
        raise ValueError("No transaction tables or date-prefixed rows could be extracted from the PDF.")
    return pd.DataFrame(records)


def load_statement(file_path: str | Path, password: Optional[str] = None) -> pd.DataFrame:
    """Load a raw bank statement from CSV, Excel (.xlsx/.xls), or PDF."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Statement file not found: {path}")

    suffix = path.suffix.lower()

    if suffix == ".csv":
        preview = pd.read_csv(path, header=None, dtype=str, nrows=30, keep_default_na=False)
        header_idx = _find_header_row(preview)
        if header_idx is not None and header_idx > 0:
            df = pd.read_csv(path, header=header_idx, dtype=str)
        else:
            df = pd.read_csv(path, dtype=str)
    elif suffix in {".xlsx", ".xls"}:
        preview = pd.read_excel(path, header=None, dtype=str, nrows=30)
        header_idx = _find_header_row(preview)
        if header_idx is not None and header_idx > 0:
            df = pd.read_excel(path, header=header_idx, dtype=str)
        else:
            df = pd.read_excel(path, dtype=str)
    elif suffix == ".pdf":
        if pdfplumber is None:
            raise RuntimeError(
                "PDF parsing requires 'pdfplumber'. Install it with: pip install pdfplumber"
            )
        rows: list[list[str]] = []
        try:
            with pdfplumber.open(path, password=password or "") as pdf:
                for page in pdf.pages:
                    tables = page.extract_tables() or []
                    for table in tables:
                        for row in table:
                            if row and any(cell is not None and str(cell).strip() for cell in row):
                                rows.append([str(c).strip() if c is not None else "" for c in row])

                if len(rows) >= 2:
                    raw_df = pd.DataFrame(rows)
                    header_idx = _find_header_row(raw_df) or 0
                    df = raw_df.iloc[header_idx + 1 :].copy()
                    df.columns = raw_df.iloc[header_idx].tolist()
                else:
                    df = _extract_pdf_text_rows(pdf)
        except Exception as exc:
            if "PDFPasswordIncorrect" in repr(exc) or "password" in str(exc).lower():
                raise ValueError(
                    "This PDF is password-protected. Please provide the PDF password or upload an unlocked PDF/CSV/Excel file."
                ) from exc
            raise
    else:
        raise ValueError(f"Unsupported file format '{suffix}'. Supported: .csv, .xlsx, .xls, .pdf")

    df = df.loc[:, [c for c in df.columns if str(c).strip() and not str(c).startswith("Unnamed:")]]
    return df.reset_index(drop=True)


def _clean_text(text: object) -> str:
    if pd.isna(text):
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def extract_merchant(text: object) -> str:
    """Extract a readable merchant/payee name from bank narration or UPI strings."""
    cleaned = _clean_text(text)
    if not cleaned:
        return "Unknown"

    upper = cleaned.upper()

    if upper.startswith("UPI/"):
        parts = [p.strip() for p in cleaned.split("/") if p.strip()]
        for part in parts[2:]:
            p_upper = part.upper()
            if p_upper.isdigit() and len(p_upper) >= 6:
                continue
            if p_upper in _BANK_NOISE_TOKENS or any(b in p_upper for b in ("BANK", "LIMITED", "YBS")):
                continue
            if len(part) >= 2:
                return part.title()

    tokens = [t.strip() for t in re.split(r"[/|,-]+", cleaned) if t.strip()]
    for token in tokens:
        t_upper = token.upper()
        if t_upper.isdigit() and len(t_upper) >= 6:
            continue
        if t_upper in _BANK_NOISE_TOKENS:
            continue
        if len(token) > 2 and re.search(r"[A-Za-z]", token):
            return token[:60].title()

    return cleaned[:40].title()


def map_category(text: object, amount: Optional[float] = None) -> str:
    """Map transaction description/merchant to a spending or income category."""
    txt = _clean_text(text).lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(kw in txt for kw in keywords):
            return category

    if amount is not None and amount > 0:
        return "Income & Refund"
    return "Others"


def _ml_refine_categories(df: pd.DataFrame) -> pd.DataFrame:
    """Use TF-IDF + LogisticRegression trained on rule-labeled rows to classify remaining 'Others'."""
    labeled_mask = df["category"] != "Others"
    others_mask = df["category"] == "Others"
    if others_mask.sum() == 0 or labeled_mask.sum() < 20:
        return df

    train_df = df[labeled_mask]
    if train_df["category"].nunique() < 2:
        return df

    train_texts = (train_df["merchant"].astype(str) + " " + train_df["description"].astype(str)).tolist()
    test_df = df[others_mask]
    test_texts = (test_df["merchant"].astype(str) + " " + test_df["description"].astype(str)).tolist()

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=1500)
    X_train = vectorizer.fit_transform(train_texts)
    clf = LogisticRegression(max_iter=500, class_weight="balanced")
    clf.fit(X_train, train_df["category"])

    X_test = vectorizer.transform(test_texts)
    probs = clf.predict_proba(X_test)
    classes = clf.classes_

    refined_cats = []
    for row_probs in probs:
        best_idx = int(row_probs.argmax())
        if float(row_probs[best_idx]) >= 0.55:
            refined_cats.append(str(classes[best_idx]))
        else:
            refined_cats.append("Others")

    out = df.copy()
    out.loc[others_mask, "category"] = refined_cats
    return out


def _detect_columns(df: pd.DataFrame) -> dict[str, Optional[str]]:
    cols = [str(c) for c in df.columns]
    lower_map = {c: c.lower().strip() for c in cols}

    date_col = next((c for c, l in lower_map.items() if "date" in l), None)
    desc_col = next(
        (c for c, l in lower_map.items() if any(k in l for k in ("partic", "desc", "narrat", "remark", "detail"))),
        None,
    )
    debit_col = next((c for c, l in lower_map.items() if any(k in l for k in ("debit", "withdraw", "dr"))), None)
    credit_col = next((c for c, l in lower_map.items() if any(k in l for k in ("credit", "deposit", "cr"))), None)
    amount_col = next((c for c, l in lower_map.items() if l in {"amount", "amt", "transaction amount"}), None)
    type_col = next((c for c, l in lower_map.items() if l in {"type", "dr/cr", "d/c"}), None)

    return {
        "date": date_col,
        "description": desc_col,
        "debit": debit_col,
        "credit": credit_col,
        "amount": amount_col,
        "type": type_col,
    }


def _to_float(val: object) -> Optional[float]:
    if pd.isna(val):
        return None
    s = re.sub(r"[^\d.\-]", "", str(val).replace(",", "").strip())
    if not s or s in {"-", "."}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize raw bank statement DataFrame into [date, merchant, description, amount, category]."""
    cols = _detect_columns(df)
    if not cols["date"]:
        raise ValueError(f"Could not detect a date column in columns: {list(df.columns)}")
    if not (cols["amount"] or cols["debit"] or cols["credit"]):
        raise ValueError(f"Could not detect amount/debit/credit columns in: {list(df.columns)}")

    records: list[dict] = []
    for _, row in df.iterrows():
        raw_date = _clean_text(row.get(cols["date"], ""))
        if not raw_date:
            continue

        parsed_date = pd.to_datetime(raw_date, dayfirst=True, errors="coerce")
        if pd.isna(parsed_date):
            parsed_date = pd.to_datetime(raw_date, dayfirst=False, errors="coerce")
        if pd.isna(parsed_date):
            continue

        desc = _clean_text(row.get(cols["description"], "")) if cols["description"] else ""
        if desc.upper() in {"OPENING BALANCE", "CLOSING BALANCE"}:
            continue

        amount: Optional[float] = None
        if cols["amount"]:
            amt = _to_float(row.get(cols["amount"]))
            if amt is not None:
                if cols["type"]:
                    tx_type = _clean_text(row.get(cols["type"], "")).upper()
                    if tx_type.startswith("D") and amt > 0:
                        amt = -amt
                amount = amt
        else:
            credit_val = _to_float(row.get(cols["credit"])) if cols["credit"] else None
            debit_val = _to_float(row.get(cols["debit"])) if cols["debit"] else None
            if credit_val is not None and credit_val != 0:
                amount = abs(credit_val)
            elif debit_val is not None and debit_val != 0:
                amount = -abs(debit_val)

        if amount is None or amount == 0:
            continue

        merchant = extract_merchant(desc)
        category = map_category(f"{desc} {merchant}", amount=amount)

        records.append(
            {
                "date": parsed_date.strftime("%Y-%m-%d"),
                "merchant": merchant,
                "description": desc,
                "amount": round(float(amount), 2),
                "category": category,
            }
        )

    cleaned = pd.DataFrame(records, columns=["date", "merchant", "description", "amount", "category"])
    if cleaned.empty:
        raise ValueError("No valid transactions remained after cleaning.")

    cleaned = _ml_refine_categories(cleaned)
    cleaned = cleaned.sort_values("date").reset_index(drop=True)
    return cleaned


def run_cleaning_pipeline(
    raw_path: str | Path, clean_path: str | Path, password: Optional[str] = None
) -> pd.DataFrame:
    """Load raw statement, clean transactions, and persist to clean_path."""
    df_raw = load_statement(raw_path, password=password)
    df_clean = clean_transactions(df_raw)
    out = Path(clean_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(out, index=False)
    return df_clean
