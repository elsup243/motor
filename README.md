# 🏍️ Fiche de Recensement Moto de Kinshasa (Backend API)

API RESTful développée avec Django, Django Rest Framework et Celery pour gérer l'enrôlement et la délivrance des fiches de recensement des motos-taxis (et autres usages) de la Ville Province de Kinshasa.

---

## 🏗 Architecture du projet

Le projet utilise une architecture moderne conteneurisée :
- **Django & DRF** : Serveur principal pour les points de terminaisons (API).
- **PostgreSQL** : Base de données relationnelle (optimisée pour la persistance avec 10 000+ utilisteurs attendus).
- **Celery & Redis** : Gestionnaire asynchrone des tâches (Appels API DGI/CENI, envois SMS et génération PDF).
- **ReportLab** : Génération automatisée des fiches (PDF avec QR Code dynamique de sécurité).
- **Docker & Docker-Compose** : Orchestration des conteneurs.

---

## 🚀 Démarrer le Projet

Assurez-vous d'avoir `docker` et `docker-compose` installés sur votre machine (ou lancez un environnement conda Python pour du développement pur sans conteneurisation).

### Avec Docker (Recommandé)

1. **Construire et démarrer les conteneurs :**
   ```bash
   docker-compose up --build
   ```
2. **Exécuter les migrations de base de données :**
   *(Laissez les conteneurs tourner, et exécutez dans un autre terminal)*
   ```bash
   docker-compose exec web python manage.py makemigrations
   docker-compose exec web python manage.py migrate
   ```
3. **Créer un Administrateur principal :**
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

### 📚 Documentation Interactive (Swagger & ReDoc)

Une fois le logiciel lancé (via le port standard `8000`), visitez ces URL utiles :
- **Swagger UI** (Tester directement avec de vraies requêtes visuelles) : http://localhost:8000/api/docs/
- **ReDoc** (Documentation détaillée alternative) : http://localhost:8000/api/redoc/
- **Panneau Admin** : http://localhost:8000/admin/

---

## 📡 Endpoints API & Exemples d'Utilisation

> Note : Cette API est structurée autour de l'endpoint principal de soumission qui déclenche la vérification mockée (Mock CENI/DGI) sur un worker Celery, suivie du callback de paiement (Mobile Money) qui finalise la requête en générant un PDF de la fiche de recensement validée.

### 1️⃣ Soumission d'une Demande

**`POST /api/v1/applications/`**
*Cet endpoint reçoit les informations du propriétaire et du véhicule, de façon combinée, et crée les ressources dans la base.*

**Exemple de Requête Entrante (JSON) :**
```json
{
  "fiscal_year": "2026",
  "owner": {
    "name": "Mumbere Kasereka",
    "phone": "+243812345678",
    "address_number": "12",
    "address_avenue": "Lumumba",
    "address_quartier": "Matonge",
    "address_commune": "Kalamu",
    "id_type": "CARTE_ELECTEUR",
    "id_number": "CENI-987654321-KIN"
  },
  "vehicle": {
    "genre": "MOTORCYCLE",
    "brand": "Haojue",
    "color": "Rouge",
    "chassis_number": "HAO-2023-11223344",
    "engine_number": "ENG-556677",
    "fiscal_power": "12CV",
    "plate_number": "KIN-1234-A",
    "usage": "TAXI"
  }
}
```

**Exemple de Réponse Réussie `201 Created` :**
```json
{
  "message": "Demande soumise avec succès. En attente de vérification des documents (Mock DGI/CENI).",
  "application": {
    "id": "c1f1fdb9-dfbe-4712-ba78-98e3b09cedc7",
    "vehicle": { ... },
    "status": "PENDING",
    "fiscal_year": "2026",
    "payment_token": null,
    "pdf_document": null,
    "created_at": "2026-03-30T09:30:00Z",
    "updated_at": "2026-03-30T09:30:00Z"
  }
}
```

---

### 2️⃣ Initialisation d'un Paiement Mobile

**`POST /api/v1/payments/initiate/`**
*Cet endpoint simule la logique métier "Push STK" demandant au client de confirmer le paiement sur le téléphone. Ne marche que si l'état de la demande de l'étape 1 est `DOCUMENT_VERIFIED` (les vérifications Celery ne prennent que 2-3 secondes).*

**Exemple de Requête Entrante :**
```json
{
  "application_id": "c1f1fdb9-dfbe-4712-ba78-98e3b09cedc7",
  "provider": "M_PESA",
  "phone_number": "+243812345678",
  "amount": 25000.00
}
```

**Exemple de Réponse :**
```json
{
  "message": "Paiement initialisé via M_PESA.",
  "transaction_ref": "TX-A1B2C3D4E5",
  "note": "Attente d'un callback webhook sur POST /api/v1/payments/callback/"
}
```

---

### 3️⃣ Callback de Validation (Webhook)

**`POST /api/v1/payments/callback/`**
*M-Pesa, Flash ou Airtel Money utilise ce Webhook pour confirmer de manière sécurisée ou non l'état du paiement. Si succès, déclenche la création du PDF via ReportLab en local sur le conteneur.*

**Exemple de Requête Entrante (JSON provenant de l'Opérateur Financier) :**
```json
{
  "transaction_ref": "TX-A1B2C3D4E5",
  "status_code": 200,
  "provider_ref": "M-PESA-REF-X987"
}
```

**Exemple de Réponse `200 OK`:**
```json
{
  "message": "Paiement validé. Génération du PDF en cours."
}
```

*(Dans l'espace `/admin` ou dans `/media/recensements_pdfs`, le fichier PDF avec le QR Code verra le jour dans les fractions de secondes suivantes).*

---

### 4️⃣ Vérifier le Détail d'une Application (GET API)

**`GET /api/v1/applications/{id}/`**

> Ce point permet à votre front-end ou appli mobile d'afficher au client l'état d'évolution finale, et de lui proposer de télécharger le lien PDF de la fiche `pdf_document`.

**Exemple de Réponse `200 OK` (État complet après paiement) :**
```json
{
  "id": "c1f1fdb9-dfbe-4712-ba78-98e3b09cedc7",
  "vehicle": {
      "id": "cfa-abc2-xxx...",
      "owner": "xyz-...",
      "genre": "MOTORCYCLE",
      "chassis_number": "HAO-2023-11223344", ...
  },
  "status": "ISSUED",
  "fiscal_year": "2026",
  "payment_token": "TX-A1B2C3D4E5",
  "pdf_document": "/media/recensements_pdfs/fiche_recensement_c1f1fdb9.pdf",
  "created_at": "2026-03-30T09:30:00.0000Z",
  "updated_at": "2026-03-30T09:32:00.0000Z"
}
```

---
## 💡 Notes et Considérations

- **Mock Services (SMS, CENI, DGI)** : Conformément à la volonté de garder les coûts de départ ou tester sans API payantes, tous les services SMS utilisent l'écran console du `celery-worker`. Gardez un oeil sur : `docker-compose logs -f celery` pour voir les logs d'envoi.
- **Stockage PDF** : Les fichiers temporaires (QR Codes) et PDF finaux sont générés en local et hébergés dans `media/`.
- **JWT & Auth** : L'API est prête à recevoir les jetons `rest_framework_simplejwt`. Les paramètres initiaux sont en place dans `settings.py`. On peut intégrer une logique de connexion propriétaire/SMS Code pour l'auto-délivrance de token sur demande.
