# 🎅 Secret Santa

**👉 Live app: [crafties-santa.streamlit.app](https://crafties-santa.streamlit.app)**

A tiny, festive Secret Santa app built with Python and [Streamlit](https://streamlit.io). The organizer types in the participants' names, draws them at random, and gets one personal link per person. Each participant opens their own link to discover who they are the Secret Santa of, with snow falling and a gift card reveal. 🎁❄️

## ✨ Highlights

- **No database, no stored data.** The result of the draw exists only inside the personal links, encrypted. Nothing is saved on the server.
- **Spoiler-free for the organizer.** The admin page only shows each participant's name and link, never who gives to whom. The organizer can therefore take part in the draw like everyone else.
- **Fair draw.** Nobody can draw themselves, and everyone gives and receives exactly one gift. The draw uses cryptographically secure randomness.
- **Tamper-proof links.** Each link holds an AES-256-GCM-encrypted token. It cannot be read, edited or forged without the secret key.
- **Short links**, easy to paste in a text message or an email.
- **Christmas look**: fir-green theme, candy-cane stripe, falling snowflakes and an animated gift card.

## 🎄 How it works

### For the organizer

1. Open the app (without any `?t=` in the address) and enter the admin password.
2. Type the participants' names, one per line. The app removes extra spaces and blank lines and checks that there are at least 3 participants and no duplicate names (case-insensitive).
3. Click **Draw names**. The app shows one personal link per participant, each with a copy button.
4. Send each person **their own** link, privately (text, WhatsApp, email…).

> ⚠️ **Each new draw creates new links.** If you redraw after sending some links, the old ones still show the old draw: send everyone their new link.
>
> 💡 The links disappear from the admin page when it is closed or reloaded, so send them all in one go. Links that were already sent keep working forever.

### For participants

Open your personal link, e.g. `https://crafties-santa.streamlit.app/?t=…`. The page greets you by name and reveals who you are the Secret Santa of. If a link is incomplete or corrupted, a friendly message asks you to check it with the organizer.

### Under the hood

- The draw is a random *derangement*: the list is shuffled with `secrets.SystemRandom` until nobody is matched with themselves.
- Each link holds a token: `"giver\nreceiver"` encrypted with AES-256-GCM (random 12-byte nonce plus authentication tag), encoded in URL-safe base64.
- The encryption key and the admin password are stored in Streamlit secrets, never in the code.

## 🛠️ Run it locally

1. **Install the dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

2. **Generate an encryption key:**

   ```bash
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   This prints 32 random bytes in base64, used as the AES-256 key. The secret is named `FERNET_KEY` for historical reasons.

   > ⚠️ **Never change `FERNET_KEY` once links have been sent**, or they will stop working.

3. **Create `.streamlit/secrets.toml`** from the template `.streamlit/secrets.toml.example`. This file is ignored by git.

   ```toml
   FERNET_KEY = "the-key-from-step-2"
   ADMIN_PASSWORD = "a-strong-password"
   APP_URL = "http://localhost:8501"
   ```

4. **Start the app:**

   ```bash
   streamlit run app.py
   ```

5. **Run the tests** (fictional names only):

   ```bash
   pip install pytest
   pytest
   ```

## 📁 Project structure

| File | Purpose |
| --- | --- |
| `app.py` | The whole app: draw logic, encryption, admin and participant pages |
| `tests/test_draw.py` | Tests for the draw and for the links |
| `.streamlit/config.toml` | Christmas color theme |
| `.streamlit/secrets.toml.example` | Template for the secrets |
| `requirements.txt` | Python dependencies |
