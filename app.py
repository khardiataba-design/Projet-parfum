import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from urllib.parse import quote

st.set_page_config(page_title="Parfums Arabes AIMS", page_icon="🌸", layout="wide")

# ---------- Style : fond doré et cartes élégantes ----------
st.markdown("""
<style>
/* Fond de la page */
.stApp {
    background: linear-gradient(160deg, #fdf6ec 0%, #f6e3c5 50%, #ecd2a8 100%);
}
/* Menu de gauche */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #3b2314 0%, #5c3a21 100%);
}
[data-testid="stSidebar"] * { color: #f6e3c5 !important; }
/* Titres */
h1, h2, h3 { color: #5c3a21 !important; font-family: Georgia, serif; }
/* Cartes des parfums */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: rgba(255, 255, 255, 0.75);
    border-radius: 18px !important;
    border: 1px solid #d4a857 !important;
    box-shadow: 0 4px 14px rgba(92, 58, 33, 0.15);
}
/* Bandeau d'accueil */
.bandeau {
    background: linear-gradient(120deg, #3b2314, #8a5a2b);
    color: #fdf6ec; padding: 28px; border-radius: 20px;
    text-align: center; margin-bottom: 20px;
}
.bandeau h1 { color: #f3c969 !important; margin: 0; }
/* Image de remplacement (quand il n'y a pas de photo) */
.flacon {
    height: 170px; border-radius: 14px; display: flex;
    align-items: center; justify-content: center; font-size: 70px;
}
.prix { color: #8a5a2b; font-size: 22px; font-weight: bold; }
.badge {
    background: #f3c969; color: #3b2314; padding: 3px 10px;
    border-radius: 12px; font-size: 13px; margin-right: 5px;
}
</style>
""", unsafe_allow_html=True)

# Couleur et emoji pour chaque senteur (utilisés quand il n'y a pas de photo)
style_senteur = {
    "Oud":    {"emoji": "🪵", "couleur": "linear-gradient(135deg, #3b2314, #8a5a2b)"},
    "Musc":   {"emoji": "🤍", "couleur": "linear-gradient(135deg, #d9cfc1, #f7f2ea)"},
    "Sucré":  {"emoji": "🍯", "couleur": "linear-gradient(135deg, #f7b8c8, #fde2e8)"},
    "Frais":  {"emoji": "🍋", "couleur": "linear-gradient(135deg, #9fd8cb, #e3f6f1)"},
    "Fruité": {"emoji": "🍑", "couleur": "linear-gradient(135deg, #f9b27a, #fde3cc)"},
}

# ---------- 0. Tes réglages ----------
MON_NUMERO = "+221 778125366"  # ton numéro WhatsApp, sans + ni espaces (ex : 221771234567)

# Le mot de passe est lu dans les "Secrets" de Streamlit Cloud.
# Sur ton ordinateur, c'est "aims2026" qui est utilisé.
try:
    MOT_DE_PASSE = st.secrets["MOT_DE_PASSE"]
except Exception:
    MOT_DE_PASSE = "aims2026"

# ---------- 1. Base de données (SQLite) ----------
conn = sqlite3.connect("commandes.db", check_same_thread=False)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS commandes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    nom TEXT,
    telephone TEXT,
    parfum TEXT,
    quantite INTEGER,
    prix_total INTEGER,
    paiement TEXT
)
""")
conn.commit()

# ---------- 2. Catalogue ----------
# ⚠️ Les PRIX sont des exemples : remplace-les par TES prix de vente.
# Supprime les parfums que tu n'as pas en stock.
# senteur : Oud, Musc, Sucré, Frais, Fruité
# image : mets tes photos dans un dossier "images" sur GitHub et écris par exemple "images/yara.jpg"
#         (ou colle un lien de photo). Si tu laisses "", une jolie carte colorée s'affiche à la place.
catalogue = [
    # --- Oud ---
    {"nom": "Oud Al Malik Casanova", "senteur": "Oud", "format": "Petit flacon", "prix": 5000, "image": ""},
    {"nom": "Al Haramain Malik Al Oudh", "senteur": "Oud", "format": "Décant 5 ml", "prix": 3500, "image": ""},
    {"nom": "Ard Al Zaafaran Malik Al Lail", "senteur": "Oud", "format": "Décant 5 ml", "prix": 3000, "image": ""},
    {"nom": "Lattafa Asad", "senteur": "Oud", "format": "Décant 5 ml", "prix": 3500, "image": ""},
    # --- Musc ---
    {"nom": "Oud Al Malik Blue Musk", "senteur": "Musc", "format": "Petit flacon", "prix": 5000, "image": ""},
    {"nom": "Al Rehab Choco Musk", "senteur": "Musc", "format": "Huile roll-on", "prix": 2500, "image": ""},
    {"nom": "Naseem Musk Tahara", "senteur": "Musc", "format": "Petit flacon", "prix": 5000, "image": ""},
    # --- Sucré ---
    {"nom": "Oud Al Malik Pink Baby", "senteur": "Sucré", "format": "Petit flacon", "prix": 5000, "image": ""},
    {"nom": "Lattafa Yara", "senteur": "Sucré", "format": "Décant 5 ml", "prix": 3500, "image": ""},
    {"nom": "Lattafa Khamrah", "senteur": "Sucré", "format": "Décant 5 ml", "prix": 4000, "image": ""},
    {"nom": "Lattafa Raghba", "senteur": "Sucré", "format": "Décant 5 ml", "prix": 3000, "image": ""},
    # --- Frais / Fruité ---
    {"nom": "Lattafa Fakhar (homme)", "senteur": "Frais", "format": "Décant 5 ml", "prix": 3500, "image": ""},
    {"nom": "Armaf Club de Nuit Intense Man", "senteur": "Fruité", "format": "Décant 5 ml", "prix": 4000, "image": ""},
    # --- Grands flacons (pour ceux qui ont plus de budget) ---
    {"nom": "Lattafa Yara 100 ml", "senteur": "Sucré", "format": "Grand flacon", "prix": 18000, "image": ""},
    {"nom": "Lattafa Asad 100 ml", "senteur": "Oud", "format": "Grand flacon", "prix": 18000, "image": ""},
]
catalogue_df = pd.DataFrame(catalogue)

# ---------- 3. Menu ----------
menu = st.sidebar.radio("Menu", ["Catalogue", "Commander", "Tableau de bord"])

# ---------- Page Catalogue ----------
if menu == "Catalogue":
    st.markdown("""
    <div class="bandeau">
        <h1>✨ Parfums Arabes AIMS ✨</h1>
        <p>Oud, musc, sucré, frais… Sentir bon sans se ruiner, livré à AIMS.</p>
    </div>
    """, unsafe_allow_html=True)
    st.caption("💡 Un décant = un petit flacon de 5 ml rempli à partir du vrai parfum. Idéal pour tester !")

    # Filtres
    senteurs = ["Toutes"] + sorted(catalogue_df["senteur"].unique().tolist())
    f1, f2 = st.columns(2)
    choix_senteur = f1.selectbox("Quelle senteur aimes-tu ?", senteurs)
    prix_max_catalogue = int(catalogue_df["prix"].max())
    prix_max = f2.slider("Budget maximum (FCFA)", 1000, prix_max_catalogue, 5000, step=500)

    resultats = catalogue_df[catalogue_df["prix"] <= prix_max]
    if choix_senteur != "Toutes":
        resultats = resultats[resultats["senteur"] == choix_senteur]

    st.write(len(resultats), "parfum(s) trouvé(s)")
    if len(resultats) == 0:
        st.info("Aucun parfum ne correspond. Augmente ton budget ou change de senteur.")

    # Affichage en grille : 3 parfums par ligne
    colonnes = st.columns(3)
    numero = 0
    for i, p in resultats.iterrows():
        with colonnes[numero % 3]:
            with st.container(border=True):
                if p["image"] != "":
                    st.image(p["image"], use_container_width=True)
                else:
                    s = style_senteur.get(p["senteur"], {"emoji": "🌸", "couleur": "#f3c969"})
                    st.markdown(
                        f'<div class="flacon" style="background:{s["couleur"]}">{s["emoji"]}</div>',
                        unsafe_allow_html=True,
                    )
                st.markdown(f"#### {p['nom']}")
                st.markdown(
                    f'<span class="badge">{p["senteur"]}</span><span class="badge">{p["format"]}</span>',
                    unsafe_allow_html=True,
                )
                st.markdown(f'<p class="prix">{p["prix"]} FCFA</p>', unsafe_allow_html=True)
        numero = numero + 1

# ---------- Page Commander ----------
elif menu == "Commander":
    st.title("🛒 Passer une commande")
    nom = st.text_input("Ton nom")
    telephone = st.text_input("Ton numéro WhatsApp")
    parfum = st.selectbox("Choisis un parfum", catalogue_df["nom"])
    quantite = st.number_input("Quantité", min_value=1, max_value=10, value=1)
    paiement = st.radio("Mode de paiement", ["Wave", "Orange Money", "Espèces"])

    prix = catalogue_df[catalogue_df["nom"] == parfum]["prix"].values[0]
    total = int(prix * quantite)
    st.write("**Total à payer :", total, "FCFA**")

    if st.button("Valider la commande"):
        if nom == "" or telephone == "":
            st.error("Merci de remplir ton nom et ton numéro.")
        else:
            date = datetime.now().strftime("%Y-%m-%d %H:%M")
            cur.execute(
                "INSERT INTO commandes (date, nom, telephone, parfum, quantite, prix_total, paiement) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (date, nom, telephone, parfum, int(quantite), total, paiement),
            )
            conn.commit()
            st.success("Merci ! Ta commande est enregistrée 🌸")

            # Bouton pour m'envoyer la commande sur WhatsApp
            message = f"Bonjour ! Je suis {nom}. Je commande {quantite} x {parfum} ({total} FCFA), paiement par {paiement}."
            lien = f"https://wa.me/{MON_NUMERO}?text={quote(message)}"
            st.link_button("📲 Confirmer sur WhatsApp", lien)

# ---------- Page Tableau de bord (pour toi seulement) ----------
elif menu == "Tableau de bord":
    st.title("📊 Tableau de bord")
    mot_de_passe = st.text_input("Mot de passe", type="password")

    if mot_de_passe == MOT_DE_PASSE:
        commandes = pd.read_sql("SELECT * FROM commandes", conn)

        if len(commandes) == 0:
            st.info("Aucune commande pour le moment.")
        else:
            col1, col2 = st.columns(2)
            col1.metric("Nombre de commandes", len(commandes))
            col2.metric("Chiffre d'affaires", f"{commandes['prix_total'].sum()} FCFA")

            st.subheader("Parfums les plus vendus")
            ventes = commandes.groupby("parfum")["quantite"].sum()
            st.bar_chart(ventes)

            st.subheader("Modes de paiement")
            st.bar_chart(commandes["paiement"].value_counts())

            st.subheader("Toutes les commandes")
            st.dataframe(commandes)
            st.download_button(
                "Télécharger en CSV",
                commandes.to_csv(index=False),
                "commandes.csv",
            )
    elif mot_de_passe != "":
        st.error("Mot de passe incorrect.")
