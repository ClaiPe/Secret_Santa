"""Secret Santa — a tiny Streamlit app with no database.

The draw result lives only inside personal links: each link carries a short
AES-GCM-encrypted token holding the giver and receiver names. The admin page
never shows who gives to whom, so the organizer can take part without spoilers.
"""

import base64
import hmac
import html
import os
import random  # only for the decorative snowflakes, never for the draw
import secrets

import streamlit as st
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_rng = secrets.SystemRandom()  # cryptographically secure randomness


# ---------------------------------------------------------------------------
# Pure, testable logic
# ---------------------------------------------------------------------------

def clean_names(text):
    """Split text into names (one per line), trimming spaces and blank lines."""
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]


def validate_names(names):
    """Return an error message, or None if the list of names is valid."""
    if len(names) < 3:
        return "Please enter at least 3 participants."
    seen = set()
    for name in names:
        if name.casefold() in seen:
            return f'"{name}" appears more than once (names are case-insensitive).'
        seen.add(name.casefold())
    return None


def derangement(names):
    """Return {giver: receiver} where nobody draws themselves.

    Shuffle until there is no fixed point: this gives a uniformly random
    derangement and needs about e ≈ 2.7 tries on average.
    """
    if len(names) < 2:
        raise ValueError("Need at least 2 names for a derangement.")
    receivers = list(names)
    while True:
        _rng.shuffle(receivers)
        if all(g != r for g, r in zip(names, receivers)):
            return dict(zip(names, receivers))


def _cipher(key=None):
    """Build an AES-256-GCM cipher from the 32-byte key stored in FERNET_KEY.

    A Fernet key is just 32 random bytes in URL-safe base64, so it works as an
    AES-256 key. AES-GCM gives much shorter tokens than Fernet, while still
    being encrypted and tamper-proof.
    """
    return AESGCM(base64.urlsafe_b64decode(key or st.secrets["FERNET_KEY"]))


def _b64encode(data):
    """URL-safe base64 without the '=' padding (shorter links)."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def make_token(giver, receiver, key=None):
    """Encrypt one assignment into a short URL-safe token.

    Payload: "giver\\nreceiver" (names never contain a newline).
    Token: base64(12-byte random nonce + ciphertext + 16-byte auth tag).
    """
    nonce = os.urandom(12)
    payload = f"{giver}\n{receiver}".encode()
    return _b64encode(nonce + _cipher(key).encrypt(nonce, payload, None))


def read_token(token, key=None):
    """Decrypt a token into (giver, receiver), or return None if invalid."""
    try:
        data = _b64decode(token)
        payload = _cipher(key).decrypt(data[:12], data[12:], None).decode()
        giver, receiver = payload.split("\n")
        return giver, receiver
    except (InvalidTag, ValueError, TypeError):  # bad base64/tag/format
        return None


# ---------------------------------------------------------------------------
# Look & feel
# ---------------------------------------------------------------------------

FESTIVE_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Mountains+of+Christmas:wght@700&display=swap');

/* Soft glow behind the page and a transparent top bar */
.stApp { background: radial-gradient(circle at 50% 0%, #1f5a43 0%, #12372A 60%); }
header[data-testid="stHeader"] { background: transparent; }

/* Candy-cane stripe at the very top */
.stApp::before {
  content: ""; position: fixed; top: 0; left: 0; right: 0; height: 8px; z-index: 1000;
  background: repeating-linear-gradient(45deg, #D7263D 0 14px, #FDF6EC 14px 28px);
}

/* Gentle snowflakes falling forever (on top of st.snow) */
.flakes { position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden; }
.flakes span {
  position: absolute; top: -2rem; color: #ffffffcc;
  animation: fall linear infinite;
}
@keyframes fall { to { transform: translateY(110vh) rotate(360deg); } }

/* Titles in a cosy Christmas font */
.santa-title {
  font-family: 'Mountains of Christmas', cursive; color: #F4C95D;
  font-size: 3.2rem; text-align: center; margin: .5rem 0 0;
  text-shadow: 0 2px 12px #0008;
}
.santa-sub { text-align: center; opacity: .8; margin-bottom: 1.5rem; }

/* The gift card shown to a participant */
.gift-card {
  background: #FDF6EC; color: #12372A; border-radius: 24px;
  border: 4px solid #F4C95D; box-shadow: 0 12px 40px #0007;
  padding: 2rem 1.5rem; text-align: center; margin-top: 1rem;
}
.gift-card .hi { font-size: 1.5rem; font-weight: 700; }
.gift-card .receiver {
  font-family: 'Mountains of Christmas', cursive; color: #D7263D;
  font-size: 3.4rem; line-height: 1.2; margin: .6rem 0;
  animation: pop .9s ease-out .3s both;
}
.gift-card .hint { opacity: .7; }
@keyframes pop { from { transform: scale(.2); opacity: 0; } 70% { transform: scale(1.12); } }
</style>
"""


def festive_look():
    """Inject the Christmas CSS and the falling snowflakes."""
    rng = random.Random(7)  # fixed seed: same flakes on every rerun
    flakes = "".join(
        f'<span style="left:{rng.uniform(0, 100):.0f}%;'
        f'font-size:{rng.uniform(.7, 1.6):.1f}rem;'
        f'animation-duration:{rng.uniform(8, 18):.0f}s;'
        f'animation-delay:-{rng.uniform(0, 18):.0f}s">❄</span>'
        for _ in range(25)
    )
    st.markdown(FESTIVE_CSS + f'<div class="flakes">{flakes}</div>', unsafe_allow_html=True)


def header(title, subtitle):
    st.markdown(f'<h1 class="santa-title">{title}</h1>'
                f'<p class="santa-sub">{subtitle}</p>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def participant_page(token):
    """Show a participant who they are the Secret Santa of."""
    header("🎄 Secret Santa 🎄", "A little secret just for you…")
    try:
        result = read_token(token)
    except Exception:  # e.g. missing or malformed FERNET_KEY secret
        result = None
    if result is None:
        st.error("This link is not valid… 🎁 Please check that you copied it "
                 "entirely, or ask the organizer for a new one.")
        return
    giver, receiver = (html.escape(name) for name in result)  # safe in HTML
    st.markdown(f"""
<div class="gift-card">
  <div class="hi">Hi {giver}! 🎅</div>
  <div>You are the Secret Santa of…</div>
  <div class="receiver">🎁 {receiver} 🎁</div>
  <div class="hint">Keep it secret! 🤫</div>
</div>""", unsafe_allow_html=True)
    st.snow()


def admin_page():
    """Password-protected page to draw names and get the personal links."""
    header("🎄 Secret Santa 🎄", "Organizer's workshop 🧝")

    # --- Password gate ---
    if not st.session_state.get("authenticated"):
        password = st.text_input("Admin password", type="password")
        if password:
            if hmac.compare_digest(password, st.secrets["ADMIN_PASSWORD"]):
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Wrong password.")
        return

    # --- Participants ---
    text = st.text_area("Participants (one name per line)", height=200)
    names = clean_names(text)
    st.warning("Each new draw creates new links. If you redraw, send everyone their new link.")

    # Ask for confirmation if a draw already exists.
    has_draw = "links" in st.session_state
    confirmed = True
    if has_draw:
        confirmed = st.checkbox("Yes, discard the current draw and create new links",
                                key="confirm_redraw")

    if st.button("Draw names", type="primary", disabled=not confirmed):
        error = validate_names(names)
        if error:
            st.error(error)
        else:
            base_url = st.secrets["APP_URL"].rstrip("/")
            pairs = derangement(names)
            # Keep only names and links: the receivers are never stored in clear.
            st.session_state.links = [
                (giver, f"{base_url}/?t={make_token(giver, receiver)}")
                for giver, receiver in pairs.items()
            ]
            st.session_state.pop("confirm_redraw", None)  # ask again next time
            st.rerun()

    # --- Results: only names and links, never the receivers ---
    if has_draw:
        st.success("🎉 Draw done! Send each person their own link.")
        for name, link in st.session_state.links:
            with st.container(border=True):
                st.markdown(f"🎁 **{name}**")
                st.code(link, language=None)  # plain text, with a copy button


def main():
    st.set_page_config(page_title="Secret Santa", page_icon="🎅")
    festive_look()
    token = st.query_params.get("t")
    if token:
        participant_page(token)  # never show the admin UI here
    else:
        admin_page()


if __name__ == "__main__":  # Streamlit runs the script as __main__
    main()
