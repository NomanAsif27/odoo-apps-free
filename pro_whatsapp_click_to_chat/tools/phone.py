"""Phone numbers for wa.me links.

wa.me wants the full international number as digits only: no ``+``, no
leading zeros, no spaces. Numbers are parsed with the ``phonenumbers``
library through Odoo's phone_validation tools when it is installed. Without
it, a simple digit rule is used: numbers that start with ``+`` or ``00`` are
international, other numbers are national numbers of the given country (a
leading trunk ``0`` is dropped).
"""

import re

from odoo.exceptions import UserError

try:
    import phonenumbers
    from odoo.addons.phone_validation.tools.phone_validation import phone_parse
except ImportError:  # pragma: no cover - depends on the server
    phonenumbers = None
    phone_parse = None

MIN_DIGITS = 8
MAX_DIGITS = 15


def _clean(number):
    return re.sub(r"[^\d+]", "", number or "")


def wa_digits(env, number, country=None):
    """Return ``number`` as international digits for wa.me, or raise a :class:`UserError`.

    :param env: Odoo environment (for translated error messages)
    :param str number: the number as typed by a user
    :param country: ``res.country`` record used for national numbers
    """
    raw = (number or "").strip()
    if not raw:
        raise UserError(env._("There is no phone number."))
    invalid = env._("%(number)s is not a valid phone number. Write it with its country code, starting with +.",
                    number=raw)

    if phonenumbers is not None:
        try:
            parsed = phone_parse(raw, country.code if country else None)
        except UserError:
            parsed = None
        if parsed:
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164).lstrip("+")
        raise UserError(invalid)

    cleaned = _clean(raw)
    digits = cleaned.replace("+", "")
    if cleaned.startswith("+"):
        result = digits
    elif digits.startswith("00"):
        result = digits[2:]
    else:
        phone_code = str(country.phone_code) if country and country.phone_code else ""
        national = digits[1:] if digits.startswith("0") else digits
        if phone_code and not (len(digits) > 10 and digits.startswith(phone_code)):
            result = phone_code + national
        else:
            # No country, or already written with its country code.
            result = digits
    if not MIN_DIGITS <= len(result) <= MAX_DIGITS or result.startswith("0"):
        raise UserError(invalid)
    return result
