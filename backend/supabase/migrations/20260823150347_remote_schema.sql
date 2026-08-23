set local check_function_bodies = off;

alter default privileges for role "postgres" in schema "public" revoke all on sequences from "anon";

alter default privileges for role "postgres" in schema "public" revoke all on sequences from "authenticated";

alter default privileges for role "postgres" in schema "public" revoke all on sequences from "service_role";

alter default privileges for role "postgres" in schema "public" revoke all on tables from "anon";

alter default privileges for role "postgres" in schema "public" revoke all on tables from "authenticated";

alter default privileges for role "postgres" in schema "public" revoke all on tables from "service_role";

create extension "vector" schema "extensions";

create table "public"."account_users" (
  "user_id"    uuid not null,
  "account_id" uuid not null,
  "role"       text,
  constraint "account_users_pkey" primary key (user_id, account_id),
  constraint "account_users_user_id_unique" unique (user_id)
);

alter table "public"."account_users"
  enable row level security;

create table "public"."accounts" (
  "account_id"      uuid                     not null default gen_random_uuid(),
  "account_name"    text                     not null,
  "plan"            text,
  "status"          text,
  "csm"             uuid,
  "contract_file"   text,
  "premium_support" boolean                  default false,
  "notes"           text,
  "created_at"      timestamp with time zone default now(),
  constraint "accounts_pkey" primary key (account_id)
);

alter table "public"."accounts"
  enable row level security;

create table "public"."orders" (
  "order_id"                  uuid                     not null default gen_random_uuid(),
  "account_id"                uuid                     not null,
  "carrier"                   text,
  "status"                    text,
  "booked_at"                 timestamp with time zone default now(),
  "pickup_window_start"       timestamp with time zone,
  "pickup_window_end"         timestamp with time zone,
  "pickup_actual_at"          timestamp with time zone,
  "shipment_fee_inr"          numeric(12,2),
  "carrier_fault"             boolean                  default false,
  "customer_fault"            boolean                  default false,
  "cancellation_requested_at" timestamp with time zone,
  "notes"                     text,
  constraint "orders_pkey" primary key (order_id)
);

alter table "public"."orders"
  enable row level security;

create table "public"."policy_documents" (
  "id"             uuid                     not null default gen_random_uuid(),
  "document_id"    text                     not null,
  "document_name"  text                     not null,
  "content"        text                     not null,
  "scope"          text                     not null,
  "document_type"  text,
  "account_id"     uuid,
  "status"         text,
  "effective_from" date,
  "term_start"     date,
  "term_end"       date,
  "authority"      text,
  "created_at"     timestamp with time zone default now(),
  "updated_at"     date,
  "embedding"      extensions.vector(2048),
  constraint "policy_documents_pkey" primary key (id)
);

alter table "public"."policy_documents"
  enable row level security;

create table "public"."tickets" (
  "ticket_id"                uuid                     not null default gen_random_uuid(),
  "account_id"               uuid                     not null,
  "created_at"               timestamp with time zone default now(),
  "status"                   text,
  "subject"                  text,
  "description"              text,
  "channel"                  text,
  "assigned_to"              uuid,
  "last_customer_message_at" timestamp with time zone,
  "historical_resolution"    text,
  "updated_at"               timestamp with time zone default now(),
  "closed_at"                timestamp with time zone,
  constraint "tickets_pkey" primary key (ticket_id)
);

alter table "public"."tickets"
  enable row level security;

create or replace function public.match_policy_documents (
  query_embedding       extensions.vector,
  authenticated_user_id uuid,
  match_count           integer
)
  returns table (
    id             uuid,
    document_id    text,
    document_name  text,
    content        text,
    scope          text,
    document_type  text,
    account_id     uuid,
    status         text,
    effective_from date,
    updated_at     date,
    term_start     date,
    term_end       date,
    authority      text,
    similarity     double precision
  )
  language sql
  stable
  AS $function$
    with user_account as (

        select au.account_id

        from public.account_users au

        where au.user_id = authenticated_user_id

        limit 1
    ),

    account_results as (

        select
            pd.id,
            pd.document_id,
            pd.document_name,
            pd.content,
            pd.scope,
            pd.document_type,
            pd.account_id,
            pd.status,
            pd.effective_from,
            pd.updated_at,
            pd.term_start,
            pd.term_end,
            pd.authority,

            1 - (
                pd.embedding <=> query_embedding
            ) as similarity

        from public.policy_documents pd

        where
            pd.scope = 'account'

            -- Only this authenticated user's account
            and pd.account_id = (
                select account_id
                from user_account
            )

            -- Current account agreement
            and pd.status = 'CURRENT'

            -- Agreement must currently be valid
            and (
                pd.term_start is null
                or pd.term_start <= current_date
            )

            and (
                pd.term_end is null
                or pd.term_end >= current_date
            )

        order by
            pd.embedding <=> query_embedding

        limit match_count
    ),

    global_results as (

        select
            pd.id,
            pd.document_id,
            pd.document_name,
            pd.content,
            pd.scope,
            pd.document_type,
            pd.account_id,
            pd.status,
            pd.effective_from,
            pd.updated_at,
            pd.term_start,
            pd.term_end,
            pd.authority,

            1 - (
                pd.embedding <=> query_embedding
            ) as similarity

        from public.policy_documents pd

        where
            pd.scope = 'global'

            -- Only currently applicable global policies
            and pd.status = 'CURRENT'

        order by
            pd.embedding <=> query_embedding

        limit match_count
    )

    select *
    from account_results

    union all

    select *
    from global_results

    order by similarity desc;

$function$;

alter table "public"."account_users"
  add constraint "account_users_user_id_fkey" foreign key (user_id) references auth.users(id) on delete cascade;

alter table "public"."accounts"
  add constraint "accounts_csm_fkey" foreign key (csm) references auth.users(id);

alter table "public"."account_users"
  add constraint "account_users_account_id_fkey" foreign key (account_id) references public.accounts(account_id) on delete cascade;

alter table "public"."orders"
  add constraint "orders_account_id_fkey" foreign key (account_id) references public.accounts(account_id) on delete cascade;

alter table "public"."policy_documents"
  add constraint "policy_documents_account_id_fkey" foreign key (account_id) references public.accounts(account_id);

alter table "public"."tickets"
  add constraint "tickets_account_id_fkey" foreign key (account_id) references public.accounts(account_id) on delete cascade;

alter table "public"."tickets"
  add constraint "tickets_assigned_to_fkey" foreign key (assigned_to) references auth.users(id);

create policy "Users can view their own account membership" on "public"."account_users"
  for select
  to "authenticated"
  using ((user_id = auth.uid()));

create policy "Users can view orders from their account" on "public"."orders"
  for select
  to "authenticated"
  using ((exists ( select 1
   from public.account_users au
  where ((au.user_id = auth.uid()) AND (au.account_id = orders.account_id)))));

create policy "Users can view tickets from their account" on "public"."tickets"
  for select
  to "authenticated"
  using ((exists ( select 1
   from public.account_users au
  where ((au.user_id = auth.uid()) AND (au.account_id = tickets.account_id)))));

comment on extension "vector" is 'vector data type and ivfflat and hnsw access methods';

grant execute on function "public"."match_policy_documents"(extensions.vector, uuid, integer) to public, "anon", "authenticated", "postgres", "service_role";

grant delete, insert, maintain, references, select, trigger, truncate, update on table "public"."account_users" to "anon", "authenticated", "postgres", "service_role";

grant delete, insert, maintain, references, select, trigger, truncate, update on table "public"."accounts" to "anon", "authenticated", "postgres", "service_role";

grant delete, insert, maintain, references, select, trigger, truncate, update on table "public"."orders" to "anon", "authenticated", "postgres", "service_role";

grant delete, insert, maintain, references, select, trigger, truncate, update on table "public"."policy_documents" to "anon", "authenticated", "postgres", "service_role";

grant delete, insert, maintain, references, select, trigger, truncate, update on table "public"."tickets" to "anon", "authenticated", "postgres", "service_role";

alter default privileges for role "postgres" in schema "public" grant select, update, usage on sequences to "anon";

alter default privileges for role "postgres" in schema "public" grant select, update, usage on sequences to "authenticated";

alter default privileges for role "postgres" in schema "public" grant select, update, usage on sequences to "service_role";

alter default privileges for role "postgres" in schema "public" grant execute on FUNCTIONS to "anon";

alter default privileges for role "postgres" in schema "public" grant execute on FUNCTIONS to "authenticated";

alter default privileges for role "postgres" in schema "public" grant execute on FUNCTIONS to "service_role";

alter default privileges for role "postgres" in schema "public" grant delete, insert, maintain, references, select, trigger, truncate, update on tables to "anon";

alter default privileges for role "postgres" in schema "public" grant delete, insert, maintain, references, select, trigger, truncate, update on tables to "authenticated";

alter default privileges for role "postgres" in schema "public" grant delete, insert, maintain, references, select, trigger, truncate, update on tables to "service_role";

