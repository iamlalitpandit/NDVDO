// =====================================================================
// NDVDO / 2 Min News — entity knowledge graph (Neo4j)
//
// Entities + entity links live in the graph (not PostgreSQL) so we can answer:
//   - "show me every story mentioning <person/org/place>"
//   - "what entities co-occur with X?" (clustering / related-story)
//   - entity-follow in the consumer app (notify when a followed entity is in news)
//
// PostgreSQL remains the canonical Story Object store; here we mirror the
// (:Story)-[:MENTIONS]->(:Entity) edges keyed by story_id.
// =====================================================================

// --------------------------- constraints (uniqueness) ---------------------------
CREATE CONSTRAINT entity_id_unique IF NOT EXISTS
FOR (e:Entity) REQUIRE e.id IS UNIQUE;

CREATE CONSTRAINT story_id_unique IF NOT EXISTS
FOR (s:Story) REQUIRE s.story_id IS UNIQUE;

CREATE CONSTRAINT topic_name_unique IF NOT EXISTS
FOR (t:Topic) REQUIRE t.name IS UNIQUE;

CREATE CONSTRAINT user_id_unique IF NOT EXISTS
FOR (u:User) REQUIRE u.id IS UNIQUE;

// --------------------------- indexes ---------------------------
CREATE INDEX entity_type_idx   IF NOT EXISTS FOR (e:Entity) ON (e.type);
CREATE INDEX entity_name_idx   IF NOT EXISTS FOR (e:Entity) ON (e.name);
CREATE INDEX story_status_idx  IF NOT EXISTS FOR (s:Story)  ON (s.status);
CREATE INDEX story_pub_idx     IF NOT EXISTS FOR (s:Story)  ON (s.published_at);

// =====================================================================
// Write patterns (parameterized — run from the enrichment service)
// =====================================================================

// 1) Upsert a story node (mirror of the canonical Postgres row).
//    :param story_id, headline, status, risk_tier, published_at
// MERGE (s:Story {story_id: $story_id})
//   SET s.headline = $headline,
//       s.status = $status,
//       s.risk_tier = $risk_tier,
//       s.published_at = datetime($published_at);

// 2) Upsert an entity and link it to a story with salience.
//    :param entity_id, type, name, story_id, role, salience
// MERGE (e:Entity {id: $entity_id})
//   SET e.type = $type, e.name = $name
// WITH e
// MATCH (s:Story {story_id: $story_id})
// MERGE (s)-[m:MENTIONS]->(e)
//   SET m.role = $role, m.salience = $salience;

// 3) Link a story to topics (category).
//    :param story_id, topic
// MATCH (s:Story {story_id: $story_id})
// MERGE (t:Topic {name: $topic})
// MERGE (s)-[:IN_TOPIC]->(t);

// 4) Consumer follows an entity or topic.
//    :param user_id, entity_id
// MERGE (u:User {id: $user_id})
// WITH u
// MATCH (e:Entity {id: $entity_id})
// MERGE (u)-[:FOLLOWS]->(e);

// =====================================================================
// Read patterns (product queries)
// =====================================================================

// A) Every published story mentioning an entity (search / entity page).
//    :param entity_id
// MATCH (s:Story)-[:MENTIONS]->(e:Entity {id: $entity_id})
// WHERE s.status = 'published'
// RETURN s ORDER BY s.published_at DESC LIMIT 20;

// B) Entities that co-occur with X (related stories / clustering signal).
//    :param entity_id
// MATCH (e:Entity {id: $entity_id})<-[:MENTIONS]-(s:Story)-[:MENTIONS]->(co:Entity)
// WHERE co.id <> $entity_id
// RETURN co.name, count(*) AS together ORDER BY together DESC LIMIT 10;

// C) Personalized: new published stories for a user's followed entities
//    (drives entity-follow push notifications — see APP_WIREFLOW.md).
//    :param user_id, since
// MATCH (u:User {id: $user_id})-[:FOLLOWS]->(e:Entity)<-[:MENTIONS]-(s:Story)
// WHERE s.status = 'published' AND s.published_at > datetime($since)
// RETURN DISTINCT s ORDER BY s.published_at DESC;
