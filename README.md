# Documentation du projet

Ce projet utilise une stack ELK pour l'indexation et la recherche des données.

## Étape 0 — Architecture

tp-pipeline-elk/
├── docker-compose.yml          → orchestre les 4 conteneurs
├── filebeat/filebeat.yml       → config de collecte (lit les logs, envoie à Logstash)
├── logstash/pipeline/logstash.conf → parsing des logs (grok) + envoi vers Elasticsearch
└── logs/login.log&quiz.log      → lignes de logs web , pour le TP

### Étape 1 — Démarrer toute la stack

Ouvre un terminal, place-toi dans le dossier décompressé, puis lance :

```bash
cd tp-pipeline-elk
docker compose up -d
```

Ça va télécharger et démarrer 4 conteneurs : Elasticsearch, Kibana, Logstash, Filebeat. Le téléchargement des images peut prendre quelques minutes la première fois.

**Vérifie que tout tourne :**

```bash
docker compose ps
```

Tu dois voir les 4 services avec un statut `Up` (Elasticsearch en `healthy` après ~30-60 secondes).

### Étape 2 — Vérifier qu'Elasticsearch répond (SOURCE → collecte terminée ? pas encore)

```bash
curl http://localhost:9200/_cluster/health?pretty
```

Tu dois voir un JSON avec `"status" : "green"` ou `"yellow"`. Si tu obtiens une erreur de connexion, attends encore un peu et réessaie — Elasticsearch met du temps à démarrer.

### Étape 3 — Vérifier que Filebeat lit bien le fichier de logs

```bash
docker compose logs filebeat --tail 20
```

Tu dois voir des lignes mentionnant qu'il a ouvert `/logs/access.log` et qu'il "harvest" (moissonne) le fichier. Pas d'erreur = bon signe.

### Étape 4 — Vérifier que Logstash a reçu et transformé les données

```bash
docker compose logs logstash --tail 30
```

Grâce au bloc `stdout { codec => rubydebug }` que j'ai mis dans le pipeline, tu dois voir chaque log affiché en JSON structuré, avec des champs bien séparés comme :

```json
{
    "client_ip" => "196.1.100.10",
    "methode" => "GET",
    "status_code" => 200,
    "requete" => "/index.html",
    ...
}
```

C'est la preuve que le **filtre grok a bien fonctionné** : le texte brut est devenu des champs structurés.

> Si tu ne vois rien ici, le problème vient soit de Filebeat (relance `docker compose restart filebeat`), soit du pattern grok qui ne correspond pas exactement au format des lignes.

### Étape 5 — Vérifier que les données sont bien indexées dans Elasticsearch

```bash
curl "http://localhost:9200/_cat/indices?v"
```

Tu dois voir apparaître un index nommé `logs-web-2026.08.10` avec `docs.count` = 15 (le nombre de lignes de logs).

### Étape 6 — Regarder le mapping généré automatiquement

```bash
curl "http://http://localhost:9200/video-logs/_mapping?pretty"
```

Regarde bien : les champs comme `client_ip`, `methode` sont en `text` (avec un sous-champ `.keyword`), et `status_code`/`taille_reponse` sont en `long` (parce qu'on a précisé `:int` dans le pattern grok). C'est le **mapping dynamique** en action (Phase 4 de ton cours) — Elasticsearch a deviné les types tout seul.

### Étape 7 — Faire une recherche (Query DSL)

Chercher toutes les requêtes en erreur (status ≥ 400) :

```bash
curl -X GET "http://localhost:9200/logs-web-2026.08.10/_search?pretty" \
-H "Content-Type: application/json" \
-d '{
    "query": {
        "range": { "status_code": { "gte": 400 } }
    }
}'
```

Tu dois voir 4 résultats (404, 500, 403, 401).

### Étape 8 — Faire des agrégations

Compter le nombre de requêtes par code de statut :

```bash
curl -X GET "http://localhost:9200/logs-web-2026.08.10/_search?pretty" \
-H "Content-Type: application/json" \
-d '{
    "size": 0,
    "aggs": {
        "par_statut": {
            "terms": { "field": "status_code" }
        }
    }
}'
```

Tu dois voir un décompte par code (200: 9, 404: 1, 500: 1, 403: 1, 401: 1).

### Étape 9 — Construire le dashboard dans Kibana

1. Ouvre ton navigateur sur **[http://localhost:5601](http://localhost:5601)**
2. Va dans **Stack Management → Data Views → Create data view**

- Name : `web-logs`
- Index pattern : `web-logs-*`
- Timestamp field : `@timestamp`
- Enregistrer

1. Va dans **Discover**, sélectionne la Data View `web-logs` → tu dois voir tes 15 documents.

- Teste une recherche KQL : `status_code >= 400`

1. Va dans **Visualize Library → Create visualization → Lens** :

- Axe horizontal : `status_code`
- Axe vertical : `Count`
- Enregistre sous le nom `Requêtes par code de statut`

1. Crée une deuxième visualisation :

- Axe horizontal : `@timestamp` (histogramme temporel)
- Axe vertical : `Count`
- Enregistre sous `Volume de requêtes dans le temps`

1. Va dans **Dashboard → Create dashboard**, ajoute tes deux visualisations, réorganise-les, enregistre.

### Récapitulatif — tu viens de parcourir tout le schéma de la Phase 15

Étape du schémaCe que tu as fait SOURCE`sample-logs/access.log`COLLECTE (Filebeat)Étape 3TRANSFORMATION (Logstash + grok)Étape 4ELASTICSEARCH (index + mapping)Étapes 5-6Recherche / AgrégationÉtapes 7-8KIBANA / DashboardÉtape 9

### Pour arrêter proprement à la fin

```bash
docker compose down
```

Ajoute `-v` (`docker compose down -v`) si tu veux aussi supprimer les données stockées et repartir de zéro la prochaine fois.

## Dashboards Kibana — Visualisations pédagogiques pertinentes

Les logs du dossier `logs/` (`login.log`, `quiz.log`, `course.jsonl`, `video.jsonl`) sont indexés par Logstash dans 4 index dédiés : `login-logs`, `quiz-logs`, `course-logs`, `video-logs`. Voici une série de visualisations Kibana qui donnent une vue d'ensemble pertinente de l'engagement des étudiants.

### Étape 10 — Créer les Data Views

Dans **Stack Management → Data Views → Create data view**, crée une Data View par index :

| Nom           | Index pattern | Timestamp field |
| ------------- | ------------- | --------------- |
| `login-logs`  | `login-logs`  | `@timestamp`    |
| `quiz-logs`   | `quiz-logs`   | `@timestamp`    |
| `course-logs` | `course-logs` | `@timestamp`    |
| `video-logs`  | `video-logs`  | `@timestamp`    |
| `all-logs`    | `*-logs`      | `@timestamp`    |

La dernière (`all-logs`, pattern `*-logs`) regroupe les 4 flux dans une seule Data View — elle sert aux visualisations qui comparent les types d'événements entre eux (champ commun `event_type` / `student_id`).

### Étape 11 — Construire les visualisations (Visualize Library → Create visualization → Lens)

Pour chaque visualisation ci-dessous : choisis la Data View indiquée, configure les axes/champs, puis **Save** sous le nom donné.

**Connexions (`login-logs`)**

1. `Connexions dans le temps` — Axe horizontal `@timestamp` (histogramme temporel) / Axe vertical `Count` / Bar vertical.
2. `Top 10 étudiants les plus actifs (connexions)` — Axe horizontal `student_id` (Top values, size 10) / Axe vertical `Count` / Bar horizontal.

**Quiz (`quiz-logs`)**

1. `Score moyen par quiz` — Axe horizontal `quiz_id` (Top values) / Axe vertical `Average(score)` / Bar vertical.
2. `Distribution des scores aux quiz` — Axe horizontal `score` (Intervals) / Axe vertical `Count` / Bar vertical (histogramme).
3. `Évolution du score moyen` — Axe horizontal `@timestamp` (histogramme temporel) / Axe vertical `Average(score)` / Line.
4. `Score moyen global` — type `Metric` / Valeur `Average(score)`.

**Cours (`course-logs`)**

1. `Popularité des cours` — Slice by `course_id` / Métrique `Count` / Donut ou Pie.
2. `Durée moyenne par cours` — Axe horizontal `course_id` / Axe vertical `Average(duration_seconds)` / Bar horizontal.

**Vidéos (`video-logs`)**

1. `Taux de complétion moyen par vidéo` — Axe horizontal `video_id` / Axe vertical `Average(completion_rate)` / Bar vertical (formate l'axe en pourcentage).
2. `Répartition des taux de complétion vidéo` — Axe horizontal `completion_rate` (Intervals) / Axe vertical `Count` / Bar vertical (histogramme).
3. `Temps de visionnage total` — type `Metric` / Valeur `Sum(watched_seconds)`.

**Vue globale (`all-logs`)**

1. `Volume d'événements par type` — Axe horizontal `event_type` (Top values) / Axe vertical `Count` / Bar vertical.
2. `Activité globale dans le temps` — Axe horizontal `@timestamp` (histogramme temporel) / Break down by `event_type` (Top values) / Axe vertical `Count` / Bar empilé (stacked).
3. `Top 10 étudiants les plus engagés` — Axe horizontal `student_id` (Top values, size 10) / Axe vertical `Count` / Bar horizontal.

### Étape 12 — Assembler le dashboard pédagogique

1. Va dans **Dashboard → Create dashboard**.
2. Ajoute les visualisations créées ci-dessus, organisées par ligne :
   - Ligne 1 (KPIs) : `Score moyen global`, `Temps de visionnage total`.
   - Ligne 2 (Vue globale) : `Volume d'événements par type`, `Activité globale dans le temps`.
   - Ligne 3 (Connexions & Quiz) : `Connexions dans le temps`, `Score moyen par quiz`.
   - Ligne 4 (Cours & Vidéos) : `Popularité des cours`, `Taux de complétion moyen par vidéo`.
   - Ligne 5 (Engagement) : `Top 10 étudiants les plus engagés`, `Distribution des scores aux quiz`.
3. Ajoute un contrôle (**Controls → Add control**) sur `student_id` (Data view `all-logs`) pour filtrer tout le dashboard par étudiant en un clic.
4. Enregistre le dashboard sous le nom `Dashboard pédagogique — Engagement étudiants`.

## Expérimentations

Ajouter des exemples de requêtes pour tester différents modes de recherche :

- **Recherche full-text** : rechercher un terme dans un champ `text` (par ex. rechercher "elastic" dans le champ `description`).

Exemple Query DSL :

```bash
curl -s -X GET "http://localhost:9200/${INDEX}/_search?pretty" \
    -H "Content-Type: application/json" \
    -d '{"query":{"match":{"description":"elastic"}}}'
```

- **Recherche exacte** : rechercher une valeur exacte dans un champ `keyword` (par ex. `student_id` ou `status_code`).

Exemple Query DSL :

```bash
curl -s -X GET "http://localhost:9200/${INDEX}/_search?pretty" \
    -H "Content-Type: application/json" \
    -d '{"query":{"term":{"student_id":109}}}'
```

- **Recherche par intervalle** : par exemple `score >= X`.

Exemple Query DSL :

```bash
curl -s -X GET "http://localhost:9200/${INDEX}/_search?pretty" \
    -H "Content-Type: application/json" \
    -d '{"query":{"range":{"score":{"gte":80}}}}'
```

- **Recherche combinée** : combiner plusieurs critères (par ex. `event_type: QUIZ_SUBMITTED` ET `student_id = 109` ET `score > 80`).

Exemple Query DSL :

```bash
curl -s -X GET "http://localhost:9200/${INDEX}/_search?pretty" \
    -H "Content-Type: application/json" \
    -d '{"query":{"bool":{"must":[{"term":{"event_type":"QUIZ_SUBMITTED"}},{"term":{"student_id":109}},{"range":{"score":{"gt":80}}}]}}}'
```

Note : adaptez les noms et types de champs (`text`, `keyword`, `long`) au mapping réel de vos indices.

### Commandes curl (exemples)

Remplacez `INDEX` par le nom de votre index (ex. `web-logs-2026.08.10`).

```bash
INDEX=web-logs-2026.08.10
```

### Statistiques métier via agrégations Elasticsearch

#### 1) Combien de connexions par type ?

```bash
curl -s -X GET "http://localhost:9200/login-logs/_search?pretty" \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "par_type": {
        "terms": { "field": "action.keyword", "size": 10 }
      }
    }
  }'
```

#### 2) Combien de quiz soumis ?

```bash
curl -s -X GET "http://localhost:9200/quiz-logs/_search?pretty" \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "total_quiz": {
        "value_count": { "field": "quiz_id" }
      }
    }
  }'
```

#### 3) Quelle est la moyenne des scores ?

```bash
curl -s -X GET "http://localhost:9200/quiz-logs/_search?pretty" \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "score_moyen": {
        "avg": { "field": "score" }
      }
    }
  }'
```

#### 4) Quelle ville produit le plus d'événements ?

> Si votre index contient un champ `city` (par exemple `city.keyword`), utilisez cette requête :

```bash
curl -s -X GET "http://localhost:9200/*-logs/_search?pretty" \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "ville_plus_active": {
        "terms": { "field": "city.keyword", "size": 1 }
      }
    }
  }'
```

#### 5) Combien d'événements par étudiant ?

```bash
curl -s -X GET "http://localhost:9200/course-logs,video-logs/_search?pretty" \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "par_etudiant": {
        "terms": { "field": "student_id", "size": 20 }
      }
    }
  }'
```
