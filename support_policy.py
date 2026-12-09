"""Apply the published support policy to the facts supplied by the player."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

TOPICS = ("reward", "purchase", "refund", "account", "other")
OUT_OF_SCOPE = (
    "Bu bilgi destek politikamda yer almıyor. Eksik ödül, satın alma veya "
    "kayıp ilerleme hakkında yardımcı olabilirim."
)
PRIVATE_DATA = "Şifreni, SMS veya doğrulama kodunu, e-posta adresini ve kart bilgilerini burada paylaşma."
ACCOUNT_SUPPORT = (
    "Ayarlar → Destek bölümüne yaklaşık son oynama tarihini ve biliyorsan eski oyuncu kimliğini yaz. "
    "İlerlemenin geri yüklenmesi garanti edilemez."
)
REWARD_SUPPORT = "Ayarlar → Destek bölümüne etkinliğin adını ve oyuncu kimliğini yaz."
PURCHASE_SUPPORT = "Mağaza sipariş numaranı ve oyuncu kimliğini sohbet yerine Ayarlar → Destek bölümüne yaz."

SENSITIVE = re.compile(
    r"\b(?:sifre\w*|parola\w*|(?:sms|dogrulama|tek kullanimlik) kod\w*|"
    r"(?:e[- ]posta|mail) adres\w*|kart (?:numara|bilgi)\w*|cvv|cvc)\b|"
    r"[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?<!\d)(?:\d[ -]?){12,19}(?!\d)"
)
IDENTIFIERS = re.compile(r"\b(?:oyuncu (?:kimlig\w*|id\w*)|siparis (?:numara\w*|no\w*))\b")
REWARD = re.compile(r"\b(?:odul\w*|etkinlik\w*|turnuva\w*|festival\w*)\b")
PURCHASE = re.compile(r"\b(?:satin al\w*|odeme\w*|paket\w*|siparis\w*|magaza\w*|islem\w*)\b")
ACCOUNT = re.compile(
    r"\b(?:ilerleme\w*|misafir\w*|giris (?:yap\w*|yontem\w*)|eski (?:telefon\w*|cihaz\w*|hesap\w*))\b"
)
PENDING = re.compile(r"\b(?:beklemede|bekliyor|tamamlanmadi|onaylanmadi|isleniyor)\b")
COMPLETED = re.compile(r"\b(?:tamamlandi|onaylandi|basarili|tamamlanmis|onaylanmis)\b")
REOPENED = re.compile(r"\b(?:oyunu yeniden actim|oyunu tekrar actim|yeniden baslattim|tekrar baslattim)\b")
INBOX_CHECKED = re.compile(r"\bposta kutu\w*(?: da)? (?:baktim|kontrol ettim)\b")
STORE_CHECKED = re.compile(r"\b(?:dogru magaza hesab(?:indayim|imi kontrol ettim)|ayni magaza hesabiyla girdim)\b")
ACCOUNT_RETRIED = re.compile(r"\bayni\b.{0,35}\b(?:giris yaptim|girdim)\b")
GUEST = re.compile(r"\bmisafir(?: hesab\w*| olarak|tim)\b(?!\s+(?:degil\w*|oynamadim))")
REWARD_NOT_ENDED = re.compile(r"\b(?:bitmedi|sona ermedi|devam ediyor|suruyor)\b")
TIME_SPAN = r"(\d+(?:[.,]\d+)?)\s*(dakika|saat|gun)(?:dir|tir|dur|tur)?"
TIME_WITH_END = re.compile(
    rf"\b{TIME_SPAN}\s+(?:once\s+)?(?:bitti|sona erdi|kapandi)\b|"
    rf"\b(?:biteli|sona ereli)\s+{TIME_SPAN}\b"
)
TIME_FOLLOWUP = re.compile(rf"(?:tam\s+)?{TIME_SPAN}(?:\s+(?:once|gecti))?[.!]?\s*$")
METHOD_NAMES = {"apple": "Apple", "google": "Google", "e-posta": "e-posta", "eposta": "e-posta"}
ACCOUNT_METHOD = re.compile(r"\b(apple|google|e-posta|eposta)\b(?!\s+ile\s+(?:girmedim|oynamadim))")


def normalized(text: str) -> str:
    chars = unicodedata.normalize("NFKD", text.casefold().replace("ı", "i"))
    return "".join(char for char in chars if not unicodedata.combining(char))


def elapsed_hours(text: str, followup: bool) -> float | None:
    match = TIME_WITH_END.search(text)
    if match:
        value, unit = match.groups()[:2] if match.group(1) else match.groups()[2:]
    elif followup and (match := TIME_FOLLOWUP.fullmatch(text)):
        value, unit = match.groups()
    else:
        return None
    return float(value.replace(",", ".")) * {"dakika": 1 / 60, "saat": 1, "gun": 24}[unit]


@dataclass
class SupportPolicy:
    topic: str | None = None
    account_method: str | None = None
    reward_hours: float | None = None
    purchase_status: str | None = None
    checked_game: bool = False
    checked_inbox: bool = False
    checked_store: bool = False

    def match_topic(self, text: str) -> str | None:
        if re.search(r"\biade\w*\b", text):
            return "refund"
        if ACCOUNT.search(text) or (
            self.topic == "account" and (GUEST.search(text) or ACCOUNT_METHOD.search(text) or ACCOUNT_RETRIED.search(text))
        ):
            return "account"
        if REWARD.search(text) or (
            self.topic == "reward"
            and (elapsed_hours(text, True) is not None or REWARD_NOT_ENDED.search(text) or INBOX_CHECKED.search(text))
        ):
            return "reward"
        if PURCHASE.search(text) or (
            self.topic == "purchase" and (PENDING.search(text) or COMPLETED.search(text) or STORE_CHECKED.search(text))
        ):
            return "purchase"
        if self.topic in ("purchase", "reward") and REOPENED.search(text):
            return self.topic
        return None

    def answer(self, text: str, topic: str, sensitive: bool) -> str:
        if topic != self.topic:
            self.topic = topic
            self.account_method = None
            self.reward_hours = None
            self.purchase_status = None
            self.checked_game = self.checked_inbox = self.checked_store = False

        self.checked_game |= bool(REOPENED.search(text))
        self.checked_inbox |= bool(INBOX_CHECKED.search(text))
        self.checked_store |= bool(STORE_CHECKED.search(text))

        if topic == "reward":
            answer = self.reward_answer(text)
        elif topic == "purchase":
            answer = self.purchase_answer(text)
        elif topic == "refund":
            answer = (
                "İade talebini satın aldığın uygulama mağazası üzerinden ilet. "
                "İadeyi buradan başlatamam veya ne zaman sonuçlanacağını söyleyemem."
            )
        elif topic == "account":
            answer = self.account_answer(text)
        else:
            answer = OUT_OF_SCOPE

        return f"{PRIVATE_DATA} {answer}" if sensitive else answer

    def reward_answer(self, text: str) -> str:
        question = "Etkinlik bitti mi? Bittiyse ne kadar zaman önce sona erdi?"
        hours = elapsed_hours(text, True)
        if REWARD_NOT_ENDED.search(text):
            self.reward_hours = 0
        elif hours is not None:
            self.reward_hours = hours
        if self.reward_hours is None:
            return question
        if self.reward_hours < 24:
            return "Etkinliğin bitişinden itibaren 24 saat dolana kadar bekle. Ardından oyunu yeniden açıp oyun içi posta kutunu kontrol et."
        if self.checked_game and self.checked_inbox:
            return REWARD_SUPPORT
        return f"Oyunu yeniden açıp oyun içi posta kutunu kontrol et. Ödül hâlâ eksikse {REWARD_SUPPORT}"

    def purchase_answer(self, text: str) -> str:
        pending, completed = bool(PENDING.search(text)), bool(COMPLETED.search(text))
        if pending or completed:
            self.purchase_status = None if pending and completed else "pending" if pending else "completed"
        if self.purchase_status == "pending":
            return "İşlemin uygulama mağazasında tamamlanmasını bekle. Aynı paketi tekrar satın alma."
        if self.purchase_status == "completed":
            if self.checked_store and self.checked_game:
                return PURCHASE_SUPPORT
            return f"Doğru mağaza hesabını kontrol et ve oyunu yeniden aç. Ürün hâlâ eksikse {PURCHASE_SUPPORT}"
        return "İşlem uygulama mağazasında beklemede mi, tamamlanmış mı görünüyor?"

    def account_answer(self, text: str) -> str:
        if GUEST.search(text):
            self.account_method = None
            return f"Oyunu silme veya yeniden yükleme. {ACCOUNT_SUPPORT}"
        if match := ACCOUNT_METHOD.search(text):
            self.account_method = METHOD_NAMES[match.group(1)]
        if self.account_method:
            if ACCOUNT_RETRIED.search(text):
                return ACCOUNT_SUPPORT
            return (
                f"Aynı {self.account_method} hesabıyla ve aynı giriş yöntemini kullanarak oyuna gir. "
                f"İlerlemen hâlâ görünmezse {ACCOUNT_SUPPORT}"
            )
        return "Eski hesabın Apple, Google veya e-posta ile bağlı mıydı, yoksa misafir olarak mı oynuyordun?"
