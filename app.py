import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
from urllib.parse import quote

st.set_page_config(page_title="Parfums Arabes AIMS", page_icon="🌸")

# ---------- 0. Tes réglages ----------
MON_NUMERO = "221XXXXXXXXX"  # ton numéro WhatsApp, sans + ni espaces (ex : 221771234567)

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
# image : colle le lien d'une photo (idéalement prise par toi), ou laisse ""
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
    st.title("🌸 Parfums arabes à petits prix")
    st.write("Oud, musc, sucré, frais… Sentir bon sans se ruiner, livré à AIMS.")
    st.caption("💡 Un décant = un petit flacon de 5 ml rempli à partir du vrai parfum. Idéal pour tester !")

    # Filtres
    senteurs = ["Toutes"] + sorted(catalogue_df["senteur"].unique().tolist())
    choix_senteur = st.selectbox("Quelle senteur aimes-tu ?", senteurs)
    prix_max_catalogue = int(catalogue_df["prix"].max())
    prix_max = st.slider("Budget maximum (FCFA)", 1000, prix_max_catalogue, 5000, step=500)

    resultats = catalogue_df[catalogue_df["prix"] <= prix_max]
    if choix_senteur != "Toutes":
        resultats = resultats[resultats["senteur"] == choix_senteur]

    st.write(len(resultats), "parfum(s) trouvé(s)")
    if len(resultats) == 0:
        st.info("Aucun parfum ne correspond. Augmente ton budget ou change de senteur.")

    for i, p in resultats.iterrows():
        st.subheader(p["nom"])
        if p["image"] != "":
            st.image(p["image"], width=200)
        st.write("Senteur :", p["senteur"], "  |  Format :", p["format"])
        st.write("**Prix :", p["prix"], "FCFA**")
        st.divider()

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
