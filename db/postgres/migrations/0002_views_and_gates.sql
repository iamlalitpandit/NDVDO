-- =====================================================================
-- Views, the high-risk publishing gate, and correction propagation.
-- Depends on 0001_core.sql.
-- =====================================================================

BEGIN;

-- --------------------------- consumer feed view ---------------------------
-- Published renders ready for the app feed / brief.
CREATE VIEW published_render AS
SELECT
    r.render_id,
    r.story_id,
    s.canonical ->> 'headline'      AS headline,
    s.canonical -> 'category'       AS category,
    (s.risk_tier = 'high')          AS is_breaking,
    r.language,
    r.platform,
    r.video_url,
    r.subtitle_url,
    r.duration_s,
    r.published_at
FROM render r
JOIN story s ON s.story_id = r.story_id
WHERE r.state = 'published';

-- --------------------------- completion-rate / drop-off (North Star) -------
CREATE VIEW render_engagement AS
SELECT
    e.render_id,
    e.language,
    count(*) FILTER (WHERE e.event = 'view_start')    AS views,
    count(*) FILTER (WHERE e.event = 'view_complete') AS completes,
    ROUND(
        count(*) FILTER (WHERE e.event = 'view_complete')::numeric
        / NULLIF(count(*) FILTER (WHERE e.event = 'view_start'), 0),
        3
    ) AS completion_rate,
    ROUND(AVG(e.duration_s) FILTER (WHERE e.event = 'view_complete'), 1) AS avg_watch_s
FROM engagement_event e
GROUP BY e.render_id, e.language;

-- --------------------------- high-risk publishing gate (Invariant #3) ------
-- A high-risk story cannot transition to 'published' while it has any
-- high-impact claim that is unverified or disputed.
CREATE OR REPLACE FUNCTION enforce_publishing_gate() RETURNS trigger AS $$
BEGIN
    IF NEW.status = 'published' AND NEW.risk_tier = 'high' THEN
        IF EXISTS (
            SELECT 1 FROM claim c
            WHERE c.story_id = NEW.story_id
              AND c.impact = 'high'
              AND c.status IN ('unverified', 'disputed')
        ) THEN
            RAISE EXCEPTION
                'Publishing gate: high-risk story % has unverified/disputed high-impact claims',
                NEW.story_id;
        END IF;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER story_publishing_gate
    BEFORE UPDATE OF status ON story
    FOR EACH ROW EXECUTE FUNCTION enforce_publishing_gate();

-- --------------------------- correction propagation (Invariant #1) ---------
-- When a correction is logged, flag all live/ready renders so nothing stale
-- stays published; the pipeline then re-renders and re-publishes.
CREATE OR REPLACE FUNCTION flag_renders_on_correction() RETURNS trigger AS $$
BEGIN
    UPDATE render
       SET state = 'flagged'
     WHERE story_id = NEW.story_id
       AND state IN ('published', 'ready');

    UPDATE story
       SET status = 'corrected'
     WHERE story_id = NEW.story_id;

    INSERT INTO provenance_event (story_id, stage, actor, note)
    VALUES (NEW.story_id, 'correct', NEW.by_editor, NEW.reason);

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER correction_flags_renders
    AFTER INSERT ON correction
    FOR EACH ROW EXECUTE FUNCTION flag_renders_on_correction();

COMMIT;
