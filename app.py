import streamlit as st
import sqlite3
import pandas as pd
import base64
import os
from datetime import datetime
from urllib.parse import quote

st.set_page_config(page_title="Parfums Arabes AIMS", page_icon="🌸", layout="wide")

# ---------- 0. Tes réglages ----------
NOM_BOUTIQUE = "K2D PArfumerie"
MON_NUMERO = "221778125366"  # ton numéro WhatsApp, sans + ni espaces (ex : 221771234567)

# Deux mots de passe : un pour toi (tableau de bord), un pour la personne qui gère le stock.
# En ligne, ils sont lus dans les "Secrets" de Streamlit Cloud.
try:
    MOT_DE_PASSE = st.secrets["310109"]
except Exception:
    MOT_DE_PASSE = "aims2026"

try:
    MOT_DE_PASSE_STOCK = st.secrets["2512"]
except Exception:
    MOT_DE_PASSE_STOCK = "stock2026"

ALERTE_STOCK = 2  # on affiche une alerte quand il reste 2 pièces ou moins

# ---------- 1. Catalogue ----------
# ⚠️ Remplace les PRIX par les tiens et supprime les parfums que tu n'as pas.
# genre : Femme, Homme ou Unisexe
# ancien_prix : mets un prix plus haut pour afficher une promo, sinon 0
# image : mets ta photo dans le dossier "images" et écris "images/nom_du_fichier.jpg"
catalogue = [
    {"marque": "Oud Al Malik", "nom": "Casanova", "genre": "Unisexe", "senteur": "Oud", "format": "Petit flacon", "prix": 5000, "ancien_prix": 0, "image": "images/casanova.jpg"},
    {"marque": "Oud Al Malik", "nom": "Blue Musk", "genre": "Unisexe", "senteur": "Musc", "format": "Petit flacon", "prix": 5000, "ancien_prix": 0, "image": "images/blue_musk.jpg"},
    {"marque": "Oud Al Malik", "nom": "Pink Baby", "genre": "Femme", "senteur": "Sucré", "format": "Petit flacon", "prix": 5000, "ancien_prix": 0, "image": "images/pink_baby.jpg"},
    {"marque": "Al Haramain", "nom": "Malik Al Oudh", "genre": "Unisexe", "senteur": "Oud", "format": "Décant 5 ml", "prix": 3500, "ancien_prix": 0, "image": "images/malik_al_oudh.jpg"},
    {"marque": "Ard Al Zaafaran", "nom": "Malik Al Lail", "genre": "Unisexe", "senteur": "Oud", "format": "Décant 5 ml", "prix": 3000, "ancien_prix": 0, "image": "images/malik_al_lail.jpg"},
    {"marque": "Lattafa", "nom": "Asad", "genre": "Homme", "senteur": "Oud", "format": "Décant 5 ml", "prix": 3500, "ancien_prix": 0, "image": "images/asad.jpg"},
    {"marque": "Lattafa", "nom": "Yara", "genre": "Femme", "senteur": "Sucré", "format": "Décant 5 ml", "prix": 3500, "ancien_prix": 4000, "image": "images/yara.jpg"},
    {"marque": "Lattafa", "nom": "Khamrah", "genre": "Unisexe", "senteur": "Sucré", "format": "Décant 5 ml", "prix": 4000, "ancien_prix": 0, "image": "images/khamrah.jpg"},
    {"marque": "Lattafa", "nom": "Raghba", "genre": "Unisexe", "senteur": "Sucré", "format": "Décant 5 ml", "prix": 3000, "ancien_prix": 0, "image": "images/raghba.jpg"},
    {"marque": "Lattafa", "nom": "Fakhar", "genre": "Homme", "senteur": "Frais", "format": "Décant 5 ml", "prix": 3500, "ancien_prix": 0, "image": "images/fakhar.jpg"},
    {"marque": "Armaf", "nom": "Club de Nuit Intense", "genre": "Homme", "senteur": "Fruité", "format": "Décant 5 ml", "prix": 4000, "ancien_prix": 0, "image": "images/club_de_nuit.jpg"},
    {"marque": "Al Rehab", "nom": "Choco Musk", "genre": "Unisexe", "senteur": "Musc", "format": "Huile roll-on", "prix": 2500, "ancien_prix": 3000, "image": "images/choco_musk.jpg"},
    {"marque": "Naseem", "nom": "Musk Tahara", "genre": "Unisexe", "senteur": "Musc", "format": "Petit flacon", "prix": 5000, "ancien_prix": 0, "image": "images/musk_tahara.jpg"},
    {"marque": "Lattafa", "nom": "Yara 100 ml", "genre": "Femme", "senteur": "Sucré", "format": "Grand flacon 100 ml", "prix": 18000, "ancien_prix": 0, "image": "images/yara.jpg"},
    {"marque": "Lattafa", "nom": "Asad 100 ml", "genre": "Homme", "senteur": "Oud", "format": "Grand flacon 100 ml", "prix": 18000, "ancien_prix": 0, "image": "images/asad.jpg"},
]
catalogue_df = pd.DataFrame(catalogue)
catalogue_df["produit"] = catalogue_df["marque"] + " " + catalogue_df["nom"]

# ---------- 2. Base de données (SQLite) ----------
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
# Table du stock : chaque ligne = une entrée (achat) ou une sortie (vente, cadeau, casse...)
cur.execute("""
CREATE TABLE IF NOT EXISTS stock (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    parfum TEXT,
    mouvement TEXT,
    quantite INTEGER,
    note TEXT
)
""")
conn.commit()

# ---------- 3. Style (inspiré des grandes boutiques en ligne) ----------
st.markdown("""
<style>
/* Page blanche, on cache le menu Streamlit */
.stApp { background: #ffffff; }
header[data-testid="stHeader"] { display: none; }
.block-container { padding-top: 0 !important; max-width: 1150px; }

/* Barre noire du haut */
.entete {
    background: #000; color: #fff; padding: 16px 22px;
    display: flex; justify-content: space-between; align-items: center;
    margin: 0 -1rem;
}
.logo { font-size: 24px; font-weight: 800; letter-spacing: 3px; }
.icones { font-size: 20px; letter-spacing: 14px; }
@media (max-width: 500px) { .logo { font-size: 19px; letter-spacing: 2px; } .icones { letter-spacing: 8px; } }

/* Bandeau d'information */
.info {
    background: #000; color: #fff; border-top: 1px solid #333;
    padding: 12px 22px; margin: 0 -1rem 18px -1rem; font-size: 15px;
}

/* Grille des produits : 2 par ligne sur téléphone, 4 sur ordinateur */
.grille { display: grid; grid-template-columns: repeat(2, 1fr); gap: 26px 16px; }
@media (min-width: 800px) { .grille { grid-template-columns: repeat(4, 1fr); } }

.photo {
    background: #f5f5f5; aspect-ratio: 1 / 1; border-radius: 4px;
    display: flex; align-items: center; justify-content: center; overflow: hidden;
}
.photo img { width: 85%; height: 85%; object-fit: contain; }
.photo .vide { font-size: 50px; opacity: 0.5; }

.marque { color: #666; font-size: 15px; margin-top: 10px; }
.nom { color: #000; font-size: 17px; font-weight: 700; }
.format { color: #222; font-size: 14px; margin-bottom: 6px; }
.prix { color: #000; font-size: 19px; font-weight: 800; }
.ancien { color: #888; text-decoration: line-through; font-size: 14px; margin-left: 6px; }
.promo {
    color: #000; font-size: 13px; border-top: 1px dashed #bbb;
    padding-top: 6px; margin-top: 6px;
}

/* Boutons et pastilles en noir et blanc */
.stButton button, .stLinkButton a {
    background: #000 !important; color: #fff !important;
    border-radius: 0 !important; border: none !important;
}
h1, h2, h3 { color: #000 !important; }
</style>
""", unsafe_allow_html=True)


# ---------- 4. Petites fonctions ----------
def photo_html(chemin):
    """Renvoie le code HTML de la photo (ou une icône si la photo n'existe pas encore)."""
    if chemin.startswith("http"):
        return f'<img src="{chemin}">'
    if chemin != "" and os.path.exists(chemin):
        with open(chemin, "rb") as f:
            image_64 = base64.b64encode(f.read()).decode()
        extension = chemin.split(".")[-1].lower().replace("jpg", "jpeg")
        return f'<img src="data:image/{extension};base64,{image_64}">'
    return '<span class="vide">🧴</span>'


def carte_html(p):
    """Renvoie le code HTML d'une carte produit."""
    texte_promo = ""
    ancien = ""
    if p["ancien_prix"] > p["prix"]:
        reduction = round(100 * (p["ancien_prix"] - p["prix"]) / p["ancien_prix"])
        ancien = f'<span class="ancien">{p["ancien_prix"]} FCFA</span>'
        texte_promo = f'<div class="promo"><b>-{reduction}%</b> en ce moment</div>'
    # Tout sur une seule ligne, sinon Streamlit affiche mal le HTML
    return (
        f'<div><div class="photo">{photo_html(p["image"])}</div>'
        f'<div class="marque">{p["marque"]}</div>'
        f'<div class="nom">{p["nom"]}</div>'
        f'<div class="format">{p["format"]} · {p["genre"]}</div>'
        f'<div><span class="prix">{p["prix"]} FCFA</span>{ancien}</div>'
        f'{texte_promo}</div>'
    )


# ---------- 5. En-tête ----------
st.markdown(f"""
<div class="entete">
    <span class="logo">☰&nbsp; {NOM_BOUTIQUE}</span>
    <span class="icones">🔍♡🛍️</span>
</div>
<div class="info">🚚 Livraison gratuite à AIMS · Paiement Wave, Orange Money ou espèces</div>
""", unsafe_allow_html=True)

onglet_boutique, onglet_commande, onglet_stock, onglet_admin = st.tabs(["Boutique", "Commander", "Stock", "Tableau de bord"])

# ---------- Onglet Boutique ----------
with onglet_boutique:
    st.markdown("## Parfums")

    genre = st.pills("Genre", ["Tout", "Femme", "Homme", "Unisexe"], default="Tout", label_visibility="collapsed")

    f1, f2 = st.columns(2)
    senteurs = ["Toutes les senteurs"] + sorted(catalogue_df["senteur"].unique().tolist())
    choix_senteur = f1.selectbox("Senteur", senteurs)
    choix_prix = f2.selectbox("Prix", ["Tous les prix", "Moins de 5 000 FCFA", "5 000 FCFA et plus"])

    resultats = catalogue_df
    if genre is not None and genre != "Tout":
        resultats = resultats[resultats["genre"] == genre]
    if choix_senteur != "Toutes les senteurs":
        resultats = resultats[resultats["senteur"] == choix_senteur]
    if choix_prix == "Moins de 5 000 FCFA":
        resultats = resultats[resultats["prix"] < 5000]
    if choix_prix == "5 000 FCFA et plus":
        resultats = resultats[resultats["prix"] >= 5000]

    st.caption(f"{len(resultats)} produit(s) · Un décant = 5 ml du vrai parfum, idéal pour tester")

    if len(resultats) == 0:
        st.info("Aucun parfum ne correspond. Change les filtres.")
    else:
        cartes = ""
        for i, p in resultats.iterrows():
            cartes = cartes + carte_html(p)
        st.markdown(f'<div class="grille">{cartes}</div>', unsafe_allow_html=True)

# ---------- Onglet Commander ----------
with onglet_commande:
    st.markdown("## Passer une commande")
    nom = st.text_input("Ton nom")
    telephone = st.text_input("Ton numéro WhatsApp")
    parfum = st.selectbox("Choisis un parfum", catalogue_df["produit"])
    quantite = st.number_input("Quantité", min_value=1, max_value=10, value=1)
    paiement = st.radio("Mode de paiement", ["Wave", "Orange Money", "Espèces"], horizontal=True)

    prix = catalogue_df[catalogue_df["produit"] == parfum]["prix"].values[0]
    total = int(prix * quantite)
    st.markdown(f"### Total : {total} FCFA")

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

            message = f"Bonjour ! Je suis {nom}. Je commande {quantite} x {parfum} ({total} FCFA), paiement par {paiement}."
            lien = f"https://wa.me/{MON_NUMERO}?text={quote(message)}"
            st.link_button("📲 Confirmer sur WhatsApp", lien)

# ---------- Onglet Stock (pour la personne qui gère le stock) ----------
with onglet_stock:
    st.markdown("## Gestion du stock")
    code_stock = st.text_input("Mot de passe du stock", type="password")

    if code_stock == MOT_DE_PASSE_STOCK or code_stock == MOT_DE_PASSE:

        # 1. Ajouter un mouvement
        st.markdown("#### ➕ Noter une entrée ou une sortie")
        parfum_stock = st.selectbox("Parfum", catalogue_df["produit"], key="parfum_stock")
        mouvement = st.radio(
            "Type",
            ["Entrée (achat chez le fournisseur)", "Sortie (vente livrée)", "Sortie (cassé / perdu / offert)"],
            key="mouvement",
        )
        qte_stock = st.number_input("Quantité", min_value=1, max_value=200, value=1, key="qte_stock")
        note = st.text_input("Note (facultatif)", placeholder="Ex : livré à Awa", key="note_stock")

        if st.button("Enregistrer", key="btn_stock"):
            date = datetime.now().strftime("%Y-%m-%d %H:%M")
            cur.execute(
                "INSERT INTO stock (date, parfum, mouvement, quantite, note) VALUES (?, ?, ?, ?, ?)",
                (date, parfum_stock, mouvement, int(qte_stock), note),
            )
            conn.commit()
            st.success("C'est noté ✅")

        # 2. Calculer le stock actuel : entrées - sorties
        mouvements = pd.read_sql("SELECT * FROM stock", conn)

        if len(mouvements) == 0:
            st.info("Aucun mouvement pour le moment. Commence par noter les parfums achetés.")
        else:
            # Les entrées comptent en +, les sorties en -
            mouvements["signe"] = 1
            mouvements.loc[mouvements["mouvement"].str.startswith("Sortie"), "signe"] = -1
            mouvements["variation"] = mouvements["quantite"] * mouvements["signe"]

            stock_actuel = mouvements.groupby("parfum")["variation"].sum().reset_index()
            stock_actuel.columns = ["Parfum", "En stock"]

            st.markdown("#### 📦 Stock actuel")
            st.dataframe(stock_actuel, hide_index=True)

            # 3. Alertes
            bas = stock_actuel[stock_actuel["En stock"] <= ALERTE_STOCK]
            for i, ligne in bas.iterrows():
                if ligne["En stock"] <= 0:
                    st.error(f"🚨 {ligne['Parfum']} : rupture de stock !")
                else:
                    st.warning(f"⚠️ {ligne['Parfum']} : il ne reste que {ligne['En stock']}")

            # 4. Historique
            st.markdown("#### 🕓 Historique")
            st.dataframe(
                mouvements[["date", "parfum", "mouvement", "quantite", "note"]].sort_values("date", ascending=False),
                hide_index=True,
            )
            st.download_button("Télécharger l'historique en CSV", mouvements.to_csv(index=False), "stock.csv")

    elif code_stock != "":
        st.error("Mot de passe incorrect.")

# ---------- Onglet Tableau de bord (pour toi seulement) ----------
with onglet_admin:
    st.markdown("## Tableau de bord")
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
            st.bar_chart(commandes.groupby("parfum")["quantite"].sum())

            st.subheader("Modes de paiement")
            st.bar_chart(commandes["paiement"].value_counts())

            st.subheader("Toutes les commandes")
            st.dataframe(commandes)
            st.download_button("Télécharger en CSV", commandes.to_csv(index=False), "commandes.csv")
    elif mot_de_passe != "":
        st.error("Mot de passe incorrect.")
