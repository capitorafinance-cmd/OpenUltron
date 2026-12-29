package com.ultron.phone

/**
 * PAN, UPI IDs, Aadhaar-format numbers and one-time codes, found without any library. The same rules as
 * src/ultron/security/indian_ids.py on the PC and frontend/src/lib/scrub.ts in the HUD.
 */
object IndianIds {
    private val PAN = Regex("""(?<![A-Za-z0-9])[A-Z]{3}[ABCFGHJLPTK][A-Z]\d{4}[A-Z](?![A-Za-z0-9])""")
    private val PAN_SAID = Regex("""(\bpan\b(?:\s*(?:card|number|no\.?|is|:|-|=|hai|ka))*\s*)[a-z]{5}[ -]?\d{4}[ -]?[a-z](?![a-z0-9])""", RegexOption.IGNORE_CASE)
    private const val BANKS = "upi|ybl|ibl|axl|apl|yapl|rapl|okaxis|okhdfcbank|okicici|oksbi|paytm|ptaxis|ptyes|ptsbi|pthdfc|pz|waaxis|wahdfcbank|waicici|wasbi|" +
        "axisb|axisbank|barodampay|boi|cnrb|cboi|citi|dbs|dlb|fam|fbl|federal|freecharge|hdfcbank|hdfcbankjd|hsbc|icici|idbi|idfcbank|idfcfirst|ikwik|indianbank|" +
        "indus|jio|jupiteraxis|kbl|kotak|kvb|mahb|naviaxis|obc|payzapp|pingpay|pnb|psb|rbl|sbi|sib|slc|superyes|tapicici|timecosmos|uco|unionbank|uboi|yesbank|" +
        "yesg|yespay|abfspay|airtel|postbank"
    private val UPI = Regex("""(?<![A-Za-z0-9._-])[A-Za-z0-9][A-Za-z0-9._-]{1,255}@(?:$BANKS)(?![A-Za-z0-9_-]|\.[A-Za-z0-9])""", RegexOption.IGNORE_CASE)
    private val UPI_SAID = Regex("""(\b(?:upi|vpa|bhim)\b(?:\s*(?:id|address|is|:|-|=|hai|ka))*\s*)[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,63}(?![A-Za-z0-9_-]|\.[A-Za-z0-9])""", RegexOption.IGNORE_CASE)
    private val AADHAAR = Regex("""(?<![\d.])(?<!\d[ -])[2-9]\d{3}([ -])\d{4}\1\d{4}(?![ -]?\d)""")
    private val AADHAAR_PLAIN = Regex("""(?<![A-Za-z0-9_.])[2-9]\d{11}(?![A-Za-z0-9_])""")
    private val AADHAAR_SAID = Regex("""((?:\b(?:aa?dh?aa?r|uidai?|vid)\b|आधार)[^\d\n]{0,24})\d(?:[ -]?\d){11}(?!\d)""", RegexOption.IGNORE_CASE)
    private val CODE_FIRST = Regex(
        """(?<![\d.,₹$-])(?:\d{3}[ -]?\d{3}|\d{4,8})(?!\d|[.,]\d)(?=\s*(?:is|as|:|-|hai|है)?\s*(?:your|the|my|aapka|apka|आपका)?\s*(?:[A-Za-z]{2,20}\s+){0,2}""" +
            """(?:(?:otp|one[- ]time (?:password|passcode|code)|verification code|security code|login code|(?:upi|atm|card)[ -]?pin)\b|ओटीपी))""",
        RegexOption.IGNORE_CASE,
    )

    private val D = arrayOf("0123456789", "1234067895", "2340178956", "3401289567", "4012395678", "5987604321", "6598710432", "7659821043", "8765932104", "9876543210")
    private val P = arrayOf("0123456789", "1576283094", "5803796142", "8916043527", "9453126870", "4286573901", "2793806415", "7046913258")

    /** Aadhaar's last digit checks the others. */
    fun verhoeff(digits: String): Boolean {
        var c = 0
        digits.reversed().forEachIndexed { i, ch -> c = D[c][P[i % 8][ch - '0'] - '0'] - '0' }
        return c == 0
    }

    fun holdsAadhaar(text: String): Boolean = AADHAAR.containsMatchIn(text) || AADHAAR_SAID.containsMatchIn(text) || AADHAAR_PLAIN.findAll(text).any { verhoeff(it.value) }

    fun hide(text: String, with: String = "[hidden]"): String {
        var t = PAN.replace(text, with)
        t = PAN_SAID.replace(t) { it.groupValues[1] + with }
        if ('@' in t) {
            t = UPI.replace(t, with)
            t = UPI_SAID.replace(t) { it.groupValues[1] + with }
        }
        t = AADHAAR.replace(t, with)
        t = AADHAAR_PLAIN.replace(t) { if (verhoeff(it.value)) with else it.value }
        t = AADHAAR_SAID.replace(t) { it.groupValues[1] + with }
        return CODE_FIRST.replace(t, with)
    }
}
