"""Mithaq risk-check local rules (same logic family as Mithaq Verify)."""
def risk_check(amount, cap, category="general", allowed=None, trust=None, floor=0, self_deal=False, expired=False):
    reasons=[]; score=10
    if self_deal: reasons.append("صفقة مع النفس — حظر"); score=100
    if expired: reasons.append("التفويض منتهٍ — حظر"); score=max(score,95)
    if cap is not None and amount>cap:
        reasons.append(f"المبلغ {amount} يتجاوز حد التفويض {cap} — حظر"); score=max(score,90)
    if allowed and category not in allowed:
        reasons.append(f"الفئة {category} غير مسموحة — حظر"); score=max(score,85)
    if trust is None:
        reasons.append("طرف مقابل مجهول بلا أدلة ثقة — مراجعة"); score=max(score,58)
    elif trust<floor:
        reasons.append(f"ثقة الطرف {trust} تحت الحد {floor} — حظر"); score=max(score,88)
    if score>=85: decision="block"; label="⛔ حظر"
    elif score>=40: decision="review"; label="⚠️ مراجعة بشرية"
    else: decision="allow"; label="✅ سماح"; reasons.append("ضمن الحدود والثقة كافية")
    return {"decision":decision,"label":label,"risk_score":score,"reasons":reasons}

def parse_mithaq_args(text):
    """ /mithaq 250 500 data 70  -> amount cap category trust """
    parts=text.split()
    amount=float(parts[0]) if parts else 0
    cap=float(parts[1]) if len(parts)>1 else None
    category=parts[2] if len(parts)>2 else "general"
    trust=float(parts[3]) if len(parts)>3 else None
    return amount,cap,category,trust
