"""baseline: the whole schema in one step

Revision ID: 0017
Revises:

Squashed on 4 Dec 2026 from migrations 0001-0017 (the last one was 0017_schema_tidy). The id stays 0017 so a
database already at 0017 needs nothing; alembic/env.py moves a database at 0016 to 0017. New migrations start
at 0018 with down_revision = "0017".
"""
from alembic import op

revision = "0017"
down_revision = None
branch_labels = None
depends_on = None

SCHEMA = r"""
CREATE FUNCTION public.forbid_change() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
END $$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: assign_cores; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.assign_cores (
    event_id bigint NOT NULL,
    core_id bigint NOT NULL
);


--
-- Name: core_holds; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.core_holds (
    core_id bigint NOT NULL,
    reservation_id bigint NOT NULL
);


--
-- Name: cores; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cores (
    id bigint NOT NULL,
    segment_id bigint NOT NULL,
    number integer NOT NULL,
    port_a_id bigint,
    port_b_id bigint,
    in_use boolean DEFAULT false NOT NULL
);


--
-- Name: reservation_events; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reservation_events (
    id bigint NOT NULL,
    reservation_id bigint NOT NULL,
    type text NOT NULL,
    user_id bigint NOT NULL,
    remarks text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    customer_id bigint,
    planned_date date,
    CONSTRAINT reservation_events_corrected_ck CHECK (((type <> 'corrected'::text) OR (customer_id IS NOT NULL) OR (planned_date IS NOT NULL))),
    CONSTRAINT reservation_events_correction_ck CHECK (((type = 'corrected'::text) OR ((customer_id IS NULL) AND (planned_date IS NULL)))),
    CONSTRAINT reservation_events_type_ck CHECK ((type = ANY (ARRAY['requested'::text, 'approved'::text, 'rejected'::text, 'withdrawn'::text, 'kept'::text, 'release_requested'::text, 'released'::text, 'release_declined'::text, 'corrected'::text, 'assigned'::text, 'in_service'::text, 'service_undone'::text])))
);


--
-- Name: core_status_v; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.core_status_v AS
 SELECT c.id AS core_id,
        CASE
            WHEN c.in_use THEN 'In use'::text
            WHEN (hold.last_event = ANY (ARRAY['approved'::text, 'kept'::text, 'release_requested'::text, 'release_declined'::text, 'corrected'::text, 'released'::text, 'assigned'::text, 'in_service'::text, 'service_undone'::text])) THEN 'Reserved'::text
            WHEN (hold.last_event = 'requested'::text) THEN 'Requested'::text
            ELSE 'Available'::text
        END AS status
   FROM (public.cores c
     LEFT JOIN LATERAL ( SELECT ( SELECT re.type
                   FROM public.reservation_events re
                  WHERE (re.reservation_id = h.reservation_id)
                  ORDER BY re.created_at DESC, re.id DESC
                 LIMIT 1) AS last_event
           FROM public.core_holds h
          WHERE (h.core_id = c.id)) hold ON (true));


--
-- Name: cores_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.cores ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.cores_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: customers; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.customers (
    id bigint NOT NULL,
    name text NOT NULL,
    created_by bigint,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: customers_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.customers ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.customers_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: data_edits; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.data_edits (
    id bigint NOT NULL,
    entity text NOT NULL,
    entity_id bigint NOT NULL,
    field text NOT NULL,
    old_value text,
    new_value text,
    remarks text,
    user_id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    upload_id bigint
);


--
-- Name: data_edits_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.data_edits ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.data_edits_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: release_cores; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.release_cores (
    event_id bigint NOT NULL,
    core_id bigint NOT NULL
);


--
-- Name: service_cores; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.service_cores (
    event_id bigint NOT NULL,
    core_id bigint NOT NULL
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    id bigint NOT NULL,
    username text NOT NULL,
    display_name text NOT NULL,
    role text NOT NULL,
    password_hash text,
    must_change_password boolean DEFAULT true NOT NULL,
    active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT users_role_ck CHECK ((role = ANY (ARRAY['planner'::text, 'admin'::text])))
);


--
-- Name: events_v; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.events_v AS
 SELECT 'reservation_event'::text AS source,
    e.id AS source_id,
    'reservation'::text AS entity_type,
    e.reservation_id AS entity_id,
    e.type AS action,
    e.user_id AS actor_id,
    u.display_name AS actor,
    e.created_at AS at,
    e.remarks AS remark,
    NULL::jsonb AS before,
        CASE
            WHEN (e.type = 'corrected'::text) THEN jsonb_strip_nulls(jsonb_build_object('customer', cu.name, 'planned_date', e.planned_date))
            WHEN (k.cores IS NOT NULL) THEN jsonb_build_object('cores', k.cores)
            ELSE NULL::jsonb
        END AS after,
    NULL::bigint AS upload_id
   FROM (((public.reservation_events e
     JOIN public.users u ON ((u.id = e.user_id)))
     LEFT JOIN public.customers cu ON ((cu.id = e.customer_id)))
     LEFT JOIN LATERAL ( SELECT jsonb_agg(jsonb_build_object('core_id', c.id, 'number', c.number, 'segment_id', c.segment_id) ORDER BY c.segment_id, c.number) AS cores
           FROM (( SELECT release_cores.core_id
                   FROM public.release_cores
                  WHERE (release_cores.event_id = e.id)
                UNION ALL
                 SELECT assign_cores.core_id
                   FROM public.assign_cores
                  WHERE (assign_cores.event_id = e.id)
                UNION ALL
                 SELECT service_cores.core_id
                   FROM public.service_cores
                  WHERE (service_cores.event_id = e.id)) l
             JOIN public.cores c ON ((c.id = l.core_id)))) k ON (true))
UNION ALL
 SELECT 'data_edit'::text AS source,
    d.id AS source_id,
    d.entity AS entity_type,
    d.entity_id,
        CASE
            WHEN ((d.entity = 'core'::text) AND (d.field = ANY (ARRAY['port_a'::text, 'port_b'::text]))) THEN 'port_changed'::text
            WHEN (d.field = ANY (ARRAY['created'::text, 'site_added'::text, 'site_removed'::text])) THEN d.field
            ELSE (d.field || '_changed'::text)
        END AS action,
    d.user_id AS actor_id,
    u.display_name AS actor,
    d.created_at AS at,
    d.remarks AS remark,
    to_jsonb(d.old_value) AS before,
    to_jsonb(d.new_value) AS after,
    d.upload_id
   FROM (public.data_edits d
     JOIN public.users u ON ((u.id = d.user_id)));


--
-- Name: kmz_elements; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.kmz_elements (
    id bigint NOT NULL,
    group_id bigint NOT NULL,
    name text DEFAULT ''::text NOT NULL,
    kind text NOT NULL,
    geom public.geometry(Geometry,4326) NOT NULL,
    kmz_style jsonb DEFAULT '{}'::jsonb NOT NULL,
    CONSTRAINT kmz_elements_kind_ck CHECK ((kind = ANY (ARRAY['point'::text, 'line'::text, 'area'::text])))
);


--
-- Name: kmz_elements_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.kmz_elements_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: kmz_elements_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.kmz_elements_id_seq OWNED BY public.kmz_elements.id;


--
-- Name: kmz_groups; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.kmz_groups (
    id bigint NOT NULL,
    upload_id bigint NOT NULL,
    name text NOT NULL,
    folder_path text NOT NULL,
    segment_id bigint,
    site_id bigint,
    colour_mode text DEFAULT 'theme'::text NOT NULL,
    hidden_at timestamp with time zone,
    hidden_by bigint,
    created_by bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    route boolean DEFAULT false NOT NULL,
    CONSTRAINT kmz_groups_colour_mode_ck CHECK ((colour_mode = ANY (ARRAY['theme'::text, 'kmz'::text]))),
    CONSTRAINT kmz_groups_one_target_ck CHECK ((num_nonnulls(segment_id, site_id) = 1)),
    CONSTRAINT kmz_groups_route_needs_segment CHECK (((NOT route) OR (segment_id IS NOT NULL)))
);


--
-- Name: kmz_groups_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.kmz_groups_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: kmz_groups_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.kmz_groups_id_seq OWNED BY public.kmz_groups.id;


--
-- Name: measurements; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.measurements (
    id bigint NOT NULL,
    segment_id bigint NOT NULL,
    loss_db numeric(8,3) NOT NULL,
    tested_on date,
    upload_id bigint,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    test_method text,
    field_team text,
    core_id bigint,
    created_by bigint
);


--
-- Name: measurements_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.measurements ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.measurements_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: ports; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.ports (
    id bigint NOT NULL,
    port_id text NOT NULL,
    site_id bigint NOT NULL
);


--
-- Name: ports_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.ports ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.ports_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: reservation_cores; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reservation_cores (
    reservation_id bigint NOT NULL,
    core_id bigint NOT NULL
);


--
-- Name: reservation_events_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.reservation_events ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.reservation_events_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: reservations; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reservations (
    id bigint NOT NULL,
    customer_id bigint NOT NULL,
    planner_id bigint NOT NULL,
    planned_date date,
    is_new_customer boolean DEFAULT false NOT NULL,
    imported boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    group_label text,
    additional boolean,
    cv_ready_date date,
    remark text,
    port_info_raw text,
    unassigned_cores integer DEFAULT 0 NOT NULL,
    unassigned_segment_id bigint,
    srf_id text,
    opportunity_id text,
    CONSTRAINT reservations_unassigned_ck CHECK ((unassigned_cores >= 0)),
    CONSTRAINT reservations_unassigned_segment_ck CHECK (((unassigned_cores = 0) OR (unassigned_segment_id IS NOT NULL)))
);


--
-- Name: reservation_state_v; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.reservation_state_v AS
 SELECT reservation_id,
    status,
    last_event,
    last_event_at,
    last_reason AS last_remarks,
    stale_since,
    ((status = 'approved'::text) AND (last_event <> 'release_requested'::text) AND (((stale_since + '3 mons'::interval))::date < ((now() AT TIME ZONE 'Asia/Kuala_Lumpur'::text))::date) AND (NOT ((EXISTS ( SELECT 1
           FROM public.core_holds h
          WHERE (h.reservation_id = t.reservation_id))) AND (NOT (EXISTS ( SELECT 1
           FROM (public.core_holds h
             JOIN public.cores c ON ((c.id = h.core_id)))
          WHERE ((h.reservation_id = t.reservation_id) AND (NOT c.in_use)))))))) AS is_stale
   FROM ( SELECT r.id AS reservation_id,
                CASE
                    WHEN (ap.at IS NOT NULL) THEN
                    CASE
                        WHEN ((rel.n > 0) AND (NOT (EXISTS ( SELECT 1
                           FROM public.core_holds h
                          WHERE (h.reservation_id = r.id))))) THEN 'ended'::text
                        ELSE 'approved'::text
                    END
                    WHEN (le.type = 'rejected'::text) THEN 'rejected'::text
                    WHEN (le.type = 'withdrawn'::text) THEN 'withdrawn'::text
                    ELSE 'pending'::text
                END AS status,
            le.type AS last_event,
            le.created_at AS last_event_at,
                CASE
                    WHEN (le.type = ANY (ARRAY['rejected'::text, 'release_declined'::text])) THEN le.reason
                    ELSE NULL::text
                END AS last_reason,
            GREATEST(
                CASE
                    WHEN (r.imported AND (r.planned_date IS NOT NULL)) THEN r.planned_date
                    ELSE ((ap.at AT TIME ZONE 'Asia/Kuala_Lumpur'::text))::date
                END, ((kp.at AT TIME ZONE 'Asia/Kuala_Lumpur'::text))::date, ((su.at AT TIME ZONE 'Asia/Kuala_Lumpur'::text))::date) AS stale_since
           FROM (((((public.reservations r
             LEFT JOIN LATERAL ( SELECT e.type,
                    e.remarks AS reason,
                    e.created_at
                   FROM public.reservation_events e
                  WHERE (e.reservation_id = r.id)
                  ORDER BY e.created_at DESC, e.id DESC
                 LIMIT 1) le ON (true))
             LEFT JOIN LATERAL ( SELECT min(e.created_at) AS at
                   FROM public.reservation_events e
                  WHERE ((e.reservation_id = r.id) AND (e.type = 'approved'::text))) ap ON (true))
             LEFT JOIN LATERAL ( SELECT max(e.created_at) AS at
                   FROM public.reservation_events e
                  WHERE ((e.reservation_id = r.id) AND (e.type = 'kept'::text))) kp ON (true))
             LEFT JOIN LATERAL ( SELECT max(e.created_at) AS at
                   FROM public.reservation_events e
                  WHERE ((e.reservation_id = r.id) AND (e.type = 'service_undone'::text))) su ON (true))
             LEFT JOIN LATERAL ( SELECT count(*) AS n
                   FROM public.reservation_events e
                  WHERE ((e.reservation_id = r.id) AND (e.type = 'released'::text))) rel ON (true))) t;


--
-- Name: reservation_unassigned_v; Type: VIEW; Schema: public; Owner: -
--

CREATE VIEW public.reservation_unassigned_v AS
 SELECT r.id AS reservation_id,
    r.unassigned_segment_id AS segment_id,
        CASE
            WHEN (st.status = ANY (ARRAY['pending'::text, 'approved'::text])) THEN GREATEST((r.unassigned_cores - ( SELECT count(*) AS count
               FROM public.reservation_cores rc
              WHERE (rc.reservation_id = r.id))), (0)::bigint)
            ELSE (0)::bigint
        END AS remaining
   FROM (public.reservations r
     JOIN public.reservation_state_v st ON ((st.reservation_id = r.id)))
  WHERE (r.unassigned_cores > 0);


--
-- Name: reservations_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.reservations ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.reservations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: route_segments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.route_segments (
    route_id bigint NOT NULL,
    segment_id bigint NOT NULL,
    "position" integer NOT NULL
);


--
-- Name: routes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.routes (
    id bigint NOT NULL,
    site_a_id bigint NOT NULL,
    site_b_id bigint NOT NULL,
    geom public.geometry(LineString,4326),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT routes_sites_differ_ck CHECK ((site_a_id <> site_b_id))
);


--
-- Name: routes_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.routes ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.routes_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: segments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.segments (
    id bigint NOT NULL,
    site_a_id bigint NOT NULL,
    site_b_id bigint NOT NULL,
    region text,
    distance_km numeric(10,3),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    survey_cores integer,
    cable_size integer DEFAULT 144 NOT NULL,
    route text,
    section text,
    fiber_cut boolean DEFAULT false NOT NULL,
    CONSTRAINT segments_cable_size_ck CHECK ((cable_size > 0)),
    CONSTRAINT segments_distance_ck CHECK ((distance_km >= (0)::numeric)),
    CONSTRAINT segments_region_ck CHECK ((region = ANY (ARRAY['North'::text, 'Central'::text, 'South'::text, 'East Coast'::text]))),
    CONSTRAINT segments_sites_differ_ck CHECK ((site_a_id <> site_b_id))
);


--
-- Name: segments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.segments ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.segments_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: sessions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.sessions (
    id text NOT NULL,
    user_id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL
);


--
-- Name: sites; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.sites (
    id bigint NOT NULL,
    name text NOT NULL,
    kind text NOT NULL,
    geom public.geometry(Point,4326),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    details jsonb,
    lrd_site_id bigint,
    active boolean DEFAULT true NOT NULL,
    state text,
    city text,
    CONSTRAINT sites_kind_ck CHECK ((kind = ANY (ARRAY['site'::text, 'building'::text, 'data_center'::text, 'toc'::text])))
);


--
-- Name: sites_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.sites ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.sites_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: upload_rows; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.upload_rows (
    id bigint NOT NULL,
    upload_id bigint NOT NULL,
    row_group text NOT NULL,
    entity text NOT NULL,
    payload jsonb NOT NULL,
    warnings jsonb,
    sheet text,
    row_number integer,
    reason text,
    raw jsonb,
    status text,
    CONSTRAINT upload_rows_group_ck CHECK ((row_group = ANY (ARRAY['new'::text, 'changed'::text, 'conflict'::text, 'missing'::text, 'rejected'::text, 'needs_review'::text, 'unchanged'::text]))),
    CONSTRAINT upload_rows_status_ck CHECK ((status = ANY (ARRAY['ready'::text, 'needs_review'::text, 'rejected'::text])))
);


--
-- Name: upload_rows_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.upload_rows ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.upload_rows_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: uploads; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.uploads (
    id bigint NOT NULL,
    user_id bigint NOT NULL,
    filename text NOT NULL,
    kind text NOT NULL,
    status text DEFAULT 'staged'::text NOT NULL,
    summary jsonb,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    confirmed_at timestamp with time zone,
    CONSTRAINT uploads_kind_ck CHECK ((kind = ANY (ARRAY['excel'::text, 'kmz'::text, 'site_master'::text, 'segment_list'::text, 'data_file'::text]))),
    CONSTRAINT uploads_status_ck CHECK ((status = ANY (ARRAY['staged'::text, 'confirmed'::text, 'discarded'::text])))
);


--
-- Name: uploads_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.uploads ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.uploads_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: users_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

ALTER TABLE public.users ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME public.users_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: kmz_elements id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_elements ALTER COLUMN id SET DEFAULT nextval('public.kmz_elements_id_seq'::regclass);


--
-- Name: kmz_groups id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_groups ALTER COLUMN id SET DEFAULT nextval('public.kmz_groups_id_seq'::regclass);


--
-- Name: assign_cores assign_cores_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.assign_cores
    ADD CONSTRAINT assign_cores_pkey PRIMARY KEY (event_id, core_id);


--
-- Name: core_holds core_holds_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.core_holds
    ADD CONSTRAINT core_holds_pkey PRIMARY KEY (core_id);


--
-- Name: cores cores_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cores
    ADD CONSTRAINT cores_pkey PRIMARY KEY (id);


--
-- Name: cores cores_segment_id_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cores
    ADD CONSTRAINT cores_segment_id_number_key UNIQUE (segment_id, number);


--
-- Name: customers customers_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (id);


--
-- Name: data_edits data_edits_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.data_edits
    ADD CONSTRAINT data_edits_pkey PRIMARY KEY (id);


--
-- Name: kmz_elements kmz_elements_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_elements
    ADD CONSTRAINT kmz_elements_pkey PRIMARY KEY (id);


--
-- Name: kmz_groups kmz_groups_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_groups
    ADD CONSTRAINT kmz_groups_pkey PRIMARY KEY (id);


--
-- Name: measurements measurements_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.measurements
    ADD CONSTRAINT measurements_pkey PRIMARY KEY (id);


--
-- Name: ports ports_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ports
    ADD CONSTRAINT ports_pkey PRIMARY KEY (id);


--
-- Name: ports ports_site_port_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ports
    ADD CONSTRAINT ports_site_port_key UNIQUE (site_id, port_id);


--
-- Name: release_cores release_cores_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.release_cores
    ADD CONSTRAINT release_cores_pkey PRIMARY KEY (event_id, core_id);


--
-- Name: reservation_cores reservation_cores_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservation_cores
    ADD CONSTRAINT reservation_cores_pkey PRIMARY KEY (reservation_id, core_id);


--
-- Name: reservation_events reservation_events_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservation_events
    ADD CONSTRAINT reservation_events_pkey PRIMARY KEY (id);


--
-- Name: reservations reservations_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations
    ADD CONSTRAINT reservations_pkey PRIMARY KEY (id);


--
-- Name: route_segments route_routes_route_id_position_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.route_segments
    ADD CONSTRAINT route_routes_route_id_position_key UNIQUE (route_id, "position");


--
-- Name: route_segments route_segments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.route_segments
    ADD CONSTRAINT route_segments_pkey PRIMARY KEY (route_id, segment_id);


--
-- Name: routes routes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.routes
    ADD CONSTRAINT routes_pkey PRIMARY KEY (id);


--
-- Name: segments segments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.segments
    ADD CONSTRAINT segments_pkey PRIMARY KEY (id);


--
-- Name: service_cores service_cores_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.service_cores
    ADD CONSTRAINT service_cores_pkey PRIMARY KEY (event_id, core_id);


--
-- Name: sessions sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sessions
    ADD CONSTRAINT sessions_pkey PRIMARY KEY (id);


--
-- Name: sites sites_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sites
    ADD CONSTRAINT sites_name_key UNIQUE (name);


--
-- Name: sites sites_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sites
    ADD CONSTRAINT sites_pkey PRIMARY KEY (id);


--
-- Name: upload_rows upload_rows_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.upload_rows
    ADD CONSTRAINT upload_rows_pkey PRIMARY KEY (id);


--
-- Name: uploads uploads_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.uploads
    ADD CONSTRAINT uploads_pkey PRIMARY KEY (id);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: users users_username_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_username_key UNIQUE (username);


--
-- Name: assign_cores_core_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX assign_cores_core_id_ix ON public.assign_cores USING btree (core_id);


--
-- Name: core_holds_reservation_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX core_holds_reservation_id_ix ON public.core_holds USING btree (reservation_id);


--
-- Name: cores_port_a_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cores_port_a_id_ix ON public.cores USING btree (port_a_id);


--
-- Name: cores_port_b_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX cores_port_b_id_ix ON public.cores USING btree (port_b_id);


--
-- Name: customers_created_by_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX customers_created_by_ix ON public.customers USING btree (created_by);


--
-- Name: customers_name_lower_uq; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX customers_name_lower_uq ON public.customers USING btree (lower(name));


--
-- Name: data_edits_entity_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX data_edits_entity_ix ON public.data_edits USING btree (entity, entity_id, field, created_at);


--
-- Name: data_edits_upload_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX data_edits_upload_id_ix ON public.data_edits USING btree (upload_id);


--
-- Name: data_edits_user_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX data_edits_user_id_ix ON public.data_edits USING btree (user_id);


--
-- Name: kmz_elements_geom_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX kmz_elements_geom_ix ON public.kmz_elements USING gist (geom);


--
-- Name: kmz_elements_group_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX kmz_elements_group_id_ix ON public.kmz_elements USING btree (group_id);


--
-- Name: kmz_groups_created_by_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX kmz_groups_created_by_ix ON public.kmz_groups USING btree (created_by);


--
-- Name: kmz_groups_hidden_by_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX kmz_groups_hidden_by_ix ON public.kmz_groups USING btree (hidden_by);


--
-- Name: kmz_groups_segment_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX kmz_groups_segment_id_ix ON public.kmz_groups USING btree (segment_id);


--
-- Name: kmz_groups_site_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX kmz_groups_site_id_ix ON public.kmz_groups USING btree (site_id);


--
-- Name: kmz_groups_upload_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX kmz_groups_upload_id_ix ON public.kmz_groups USING btree (upload_id);


--
-- Name: measurements_core_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX measurements_core_ix ON public.measurements USING btree (core_id);


--
-- Name: measurements_created_by_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX measurements_created_by_ix ON public.measurements USING btree (created_by);


--
-- Name: measurements_segment_created_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX measurements_segment_created_ix ON public.measurements USING btree (segment_id, created_at);


--
-- Name: measurements_upload_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX measurements_upload_id_ix ON public.measurements USING btree (upload_id);


--
-- Name: release_cores_core_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX release_cores_core_id_ix ON public.release_cores USING btree (core_id);


--
-- Name: reservation_cores_core_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reservation_cores_core_id_ix ON public.reservation_cores USING btree (core_id);


--
-- Name: reservation_events_customer_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reservation_events_customer_id_ix ON public.reservation_events USING btree (customer_id);


--
-- Name: reservation_events_res_created_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reservation_events_res_created_ix ON public.reservation_events USING btree (reservation_id, created_at);


--
-- Name: reservation_events_user_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reservation_events_user_id_ix ON public.reservation_events USING btree (user_id);


--
-- Name: reservations_customer_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reservations_customer_id_ix ON public.reservations USING btree (customer_id);


--
-- Name: reservations_planner_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reservations_planner_id_ix ON public.reservations USING btree (planner_id);


--
-- Name: reservations_unassigned_segment_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX reservations_unassigned_segment_id_ix ON public.reservations USING btree (unassigned_segment_id);


--
-- Name: route_segments_segment_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX route_segments_segment_id_ix ON public.route_segments USING btree (segment_id);


--
-- Name: routes_site_a_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX routes_site_a_id_ix ON public.routes USING btree (site_a_id);


--
-- Name: routes_site_b_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX routes_site_b_id_ix ON public.routes USING btree (site_b_id);


--
-- Name: routes_site_pair_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX routes_site_pair_ix ON public.routes USING btree (LEAST(site_a_id, site_b_id), GREATEST(site_a_id, site_b_id));


--
-- Name: segments_site_a_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX segments_site_a_id_ix ON public.segments USING btree (site_a_id);


--
-- Name: segments_site_b_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX segments_site_b_id_ix ON public.segments USING btree (site_b_id);


--
-- Name: segments_site_pair_uq; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX segments_site_pair_uq ON public.segments USING btree (LEAST(site_a_id, site_b_id), GREATEST(site_a_id, site_b_id));


--
-- Name: service_cores_core_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX service_cores_core_id_ix ON public.service_cores USING btree (core_id);


--
-- Name: sessions_user_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX sessions_user_ix ON public.sessions USING btree (user_id);


--
-- Name: sites_geom_gix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX sites_geom_gix ON public.sites USING gist (geom);


--
-- Name: sites_lrd_site_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX sites_lrd_site_id_ix ON public.sites USING btree (lrd_site_id);


--
-- Name: sites_name_trgm_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX sites_name_trgm_ix ON public.sites USING gin (name public.gin_trgm_ops);


--
-- Name: upload_rows_upload_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX upload_rows_upload_id_ix ON public.upload_rows USING btree (upload_id);


--
-- Name: uploads_user_id_ix; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX uploads_user_id_ix ON public.uploads USING btree (user_id);


--
-- Name: assign_cores assign_cores_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER assign_cores_append_only BEFORE DELETE OR UPDATE ON public.assign_cores FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: data_edits data_edits_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER data_edits_append_only BEFORE DELETE OR UPDATE ON public.data_edits FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: measurements measurements_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER measurements_append_only BEFORE DELETE OR UPDATE ON public.measurements FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: release_cores release_cores_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER release_cores_append_only BEFORE DELETE OR UPDATE ON public.release_cores FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: reservation_cores reservation_cores_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER reservation_cores_append_only BEFORE DELETE OR UPDATE ON public.reservation_cores FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: reservation_events reservation_events_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER reservation_events_append_only BEFORE DELETE OR UPDATE ON public.reservation_events FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: reservations reservations_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER reservations_append_only BEFORE DELETE OR UPDATE ON public.reservations FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: service_cores service_cores_append_only; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER service_cores_append_only BEFORE DELETE OR UPDATE ON public.service_cores FOR EACH ROW EXECUTE FUNCTION public.forbid_change();


--
-- Name: assign_cores assign_cores_core_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.assign_cores
    ADD CONSTRAINT assign_cores_core_id_fkey FOREIGN KEY (core_id) REFERENCES public.cores(id);


--
-- Name: assign_cores assign_cores_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.assign_cores
    ADD CONSTRAINT assign_cores_event_id_fkey FOREIGN KEY (event_id) REFERENCES public.reservation_events(id);


--
-- Name: core_holds core_holds_core_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.core_holds
    ADD CONSTRAINT core_holds_core_id_fkey FOREIGN KEY (core_id) REFERENCES public.cores(id);


--
-- Name: core_holds core_holds_reservation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.core_holds
    ADD CONSTRAINT core_holds_reservation_id_fkey FOREIGN KEY (reservation_id) REFERENCES public.reservations(id);


--
-- Name: cores cores_port_a_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cores
    ADD CONSTRAINT cores_port_a_id_fkey FOREIGN KEY (port_a_id) REFERENCES public.ports(id);


--
-- Name: cores cores_port_b_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cores
    ADD CONSTRAINT cores_port_b_id_fkey FOREIGN KEY (port_b_id) REFERENCES public.ports(id);


--
-- Name: cores cores_segment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cores
    ADD CONSTRAINT cores_segment_id_fkey FOREIGN KEY (segment_id) REFERENCES public.segments(id);


--
-- Name: customers customers_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: data_edits data_edits_upload_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.data_edits
    ADD CONSTRAINT data_edits_upload_id_fkey FOREIGN KEY (upload_id) REFERENCES public.uploads(id);


--
-- Name: data_edits data_edits_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.data_edits
    ADD CONSTRAINT data_edits_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: kmz_elements kmz_elements_group_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_elements
    ADD CONSTRAINT kmz_elements_group_id_fkey FOREIGN KEY (group_id) REFERENCES public.kmz_groups(id);


--
-- Name: kmz_groups kmz_groups_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_groups
    ADD CONSTRAINT kmz_groups_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: kmz_groups kmz_groups_hidden_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_groups
    ADD CONSTRAINT kmz_groups_hidden_by_fkey FOREIGN KEY (hidden_by) REFERENCES public.users(id);


--
-- Name: kmz_groups kmz_groups_segment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_groups
    ADD CONSTRAINT kmz_groups_segment_id_fkey FOREIGN KEY (segment_id) REFERENCES public.segments(id);


--
-- Name: kmz_groups kmz_groups_site_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_groups
    ADD CONSTRAINT kmz_groups_site_id_fkey FOREIGN KEY (site_id) REFERENCES public.sites(id);


--
-- Name: kmz_groups kmz_groups_upload_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.kmz_groups
    ADD CONSTRAINT kmz_groups_upload_id_fkey FOREIGN KEY (upload_id) REFERENCES public.uploads(id);


--
-- Name: measurements measurements_core_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.measurements
    ADD CONSTRAINT measurements_core_id_fkey FOREIGN KEY (core_id) REFERENCES public.cores(id);


--
-- Name: measurements measurements_created_by_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.measurements
    ADD CONSTRAINT measurements_created_by_fkey FOREIGN KEY (created_by) REFERENCES public.users(id);


--
-- Name: measurements measurements_segment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.measurements
    ADD CONSTRAINT measurements_segment_id_fkey FOREIGN KEY (segment_id) REFERENCES public.segments(id);


--
-- Name: measurements measurements_upload_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.measurements
    ADD CONSTRAINT measurements_upload_id_fkey FOREIGN KEY (upload_id) REFERENCES public.uploads(id);


--
-- Name: ports ports_site_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.ports
    ADD CONSTRAINT ports_site_id_fkey FOREIGN KEY (site_id) REFERENCES public.sites(id);


--
-- Name: release_cores release_cores_core_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.release_cores
    ADD CONSTRAINT release_cores_core_id_fkey FOREIGN KEY (core_id) REFERENCES public.cores(id);


--
-- Name: release_cores release_cores_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.release_cores
    ADD CONSTRAINT release_cores_event_id_fkey FOREIGN KEY (event_id) REFERENCES public.reservation_events(id);


--
-- Name: reservation_cores reservation_cores_core_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservation_cores
    ADD CONSTRAINT reservation_cores_core_id_fkey FOREIGN KEY (core_id) REFERENCES public.cores(id);


--
-- Name: reservation_cores reservation_cores_reservation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservation_cores
    ADD CONSTRAINT reservation_cores_reservation_id_fkey FOREIGN KEY (reservation_id) REFERENCES public.reservations(id);


--
-- Name: reservation_events reservation_events_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservation_events
    ADD CONSTRAINT reservation_events_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(id);


--
-- Name: reservation_events reservation_events_reservation_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservation_events
    ADD CONSTRAINT reservation_events_reservation_id_fkey FOREIGN KEY (reservation_id) REFERENCES public.reservations(id);


--
-- Name: reservation_events reservation_events_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservation_events
    ADD CONSTRAINT reservation_events_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: reservations reservations_customer_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations
    ADD CONSTRAINT reservations_customer_id_fkey FOREIGN KEY (customer_id) REFERENCES public.customers(id);


--
-- Name: reservations reservations_planner_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations
    ADD CONSTRAINT reservations_planner_id_fkey FOREIGN KEY (planner_id) REFERENCES public.users(id);


--
-- Name: reservations reservations_unassigned_segment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reservations
    ADD CONSTRAINT reservations_unassigned_segment_id_fkey FOREIGN KEY (unassigned_segment_id) REFERENCES public.segments(id);


--
-- Name: route_segments route_segments_route_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.route_segments
    ADD CONSTRAINT route_segments_route_id_fkey FOREIGN KEY (route_id) REFERENCES public.routes(id);


--
-- Name: route_segments route_segments_segment_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.route_segments
    ADD CONSTRAINT route_segments_segment_id_fkey FOREIGN KEY (segment_id) REFERENCES public.segments(id);


--
-- Name: routes routes_site_a_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.routes
    ADD CONSTRAINT routes_site_a_id_fkey FOREIGN KEY (site_a_id) REFERENCES public.sites(id);


--
-- Name: routes routes_site_b_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.routes
    ADD CONSTRAINT routes_site_b_id_fkey FOREIGN KEY (site_b_id) REFERENCES public.sites(id);


--
-- Name: segments segments_site_a_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.segments
    ADD CONSTRAINT segments_site_a_id_fkey FOREIGN KEY (site_a_id) REFERENCES public.sites(id);


--
-- Name: segments segments_site_b_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.segments
    ADD CONSTRAINT segments_site_b_id_fkey FOREIGN KEY (site_b_id) REFERENCES public.sites(id);


--
-- Name: service_cores service_cores_core_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.service_cores
    ADD CONSTRAINT service_cores_core_id_fkey FOREIGN KEY (core_id) REFERENCES public.cores(id);


--
-- Name: service_cores service_cores_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.service_cores
    ADD CONSTRAINT service_cores_event_id_fkey FOREIGN KEY (event_id) REFERENCES public.reservation_events(id);


--
-- Name: sessions sessions_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sessions
    ADD CONSTRAINT sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- Name: sites sites_lrd_site_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.sites
    ADD CONSTRAINT sites_lrd_site_id_fkey FOREIGN KEY (lrd_site_id) REFERENCES public.sites(id);


--
-- Name: upload_rows upload_rows_upload_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.upload_rows
    ADD CONSTRAINT upload_rows_upload_id_fkey FOREIGN KEY (upload_id) REFERENCES public.uploads(id);


--
-- Name: uploads uploads_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.uploads
    ADD CONSTRAINT uploads_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);


--
-- PostgreSQL database dump complete
--
"""


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.get_bind().connection.driver_connection.execute(SCHEMA)  # raw psycopg: no % handling


def downgrade() -> None:
    raise NotImplementedError("the baseline cannot be downgraded; drop and recreate the database")
