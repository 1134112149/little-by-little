-- V1.5 additive migration. REVIEW BEFORE RUNNING. NEVER drop V1.4 tables.
-- Execute only on a backup-tested development project after approval.
create extension if not exists vector with schema extensions;
create extension if not exists pgroonga;

alter table public.kb_documents
  add column if not exists study_date date,
  add column if not exists tags text[] not null default '{}'::text[],
  add column if not exists active_index_version text not null default 'v14',
  add column if not exists active_index_id uuid;

create index if not exists kb_documents_owner_date_v15 on public.kb_documents(user_id,created_at desc);
create index if not exists kb_documents_owner_study_v15 on public.kb_documents(user_id,study_date);

create table if not exists public.kb_index_jobs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid not null references public.kb_documents(id) on delete cascade,
  status text not null default 'pending' check (status in ('pending','processing','completed','failed')),
  total_chunks integer not null default 0 check(total_chunks>=0),
  processed_chunks integer not null default 0 check(processed_chunks>=0),
  attempt_count integer not null default 0 check(attempt_count>=0),
  error_code text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  started_at timestamptz,
  completed_at timestamptz
);
create unique index if not exists kb_one_active_job_v15 on public.kb_index_jobs(document_id) where status in ('pending','processing');
create index if not exists kb_jobs_owner_date_v15 on public.kb_index_jobs(user_id, created_at desc);
alter table public.kb_index_jobs enable row level security;
drop policy if exists kb_jobs_owner_read_v15 on public.kb_index_jobs;
create policy kb_jobs_owner_read_v15 on public.kb_index_jobs for select to authenticated using ((select auth.uid())=user_id);
revoke all on public.kb_index_jobs from anon, authenticated;
grant select on public.kb_index_jobs to authenticated;

create table if not exists public.kb_chunks_v15 (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid not null references public.kb_documents(id) on delete cascade,
  index_id uuid not null references public.kb_index_jobs(id) on delete cascade,
  ordinal integer not null check(ordinal>=0),
  section text not null default '正文',
  section_path text[] not null default '{}'::text[],
  page_no integer,
  source_locator jsonb not null default '{}'::jsonb,
  content text not null check(length(content)>0),
  embedding extensions.vector(1024) not null,
  created_at timestamptz not null default now(),
  unique(document_id,index_id,ordinal)
);
create index if not exists kb_chunks_v15_owner_doc_idx on public.kb_chunks_v15(user_id,document_id,index_id);
create index if not exists kb_chunks_v15_vec_idx on public.kb_chunks_v15 using hnsw(embedding extensions.vector_cosine_ops) with (m=16,ef_construction=64);
create index if not exists kb_chunks_v15_lex_idx on public.kb_chunks_v15 using pgroonga(content);
alter table public.kb_chunks_v15 enable row level security;
drop policy if exists kb_chunks_owner_read_v15 on public.kb_chunks_v15;
create policy kb_chunks_owner_read_v15 on public.kb_chunks_v15 for select to authenticated using ((select auth.uid())=user_id);
revoke all on public.kb_chunks_v15 from anon, authenticated;
grant select on public.kb_chunks_v15 to authenticated;

-- All search functions use invoker permissions and enforce ownership.
create or replace function public.kb_v15_vector_search(p_embedding extensions.vector(1024),p_count integer default 20)
returns table(chunk_id uuid,document_id uuid,filename text,section text,page_no integer,content text,ordinal integer,score float8)
language sql stable security invoker set search_path=''
as $$
  select c.id,c.document_id,d.filename,c.section,c.page_no,c.content,c.ordinal,
         (1-(c.embedding operator(extensions.<=>) p_embedding))::float8
  from public.kb_chunks_v15 c
  join public.kb_documents d on d.id=c.document_id
  where c.user_id=(select auth.uid()) and d.user_id=(select auth.uid()) and d.status='ready'
    and d.active_index_version='v15' and c.index_id=d.active_index_id
  order by c.embedding operator(extensions.<=>) p_embedding
  limit least(greatest(p_count,1),30)
$$;
create or replace function public.kb_v15_terms_search(p_terms text[],p_count integer default 20)
returns table(chunk_id uuid,document_id uuid,filename text,section text,page_no integer,content text,ordinal integer,hits integer)
language sql stable security invoker set search_path=''
as $$
  select c.id,c.document_id,d.filename,c.section,c.page_no,c.content,c.ordinal,
    (select count(*)::integer from unnest(p_terms) term where length(term)>=2 and position(lower(term) in lower(c.content))>0) as hits
  from public.kb_chunks_v15 c
  join public.kb_documents d on d.id=c.document_id
  where c.user_id=(select auth.uid()) and d.user_id=(select auth.uid()) and d.status='ready'
    and d.active_index_version='v15' and c.index_id=d.active_index_id
    and c.content operator(public.&@|) p_terms
  order by hits desc, c.ordinal asc
  limit least(greatest(p_count,1),30)
$$;
revoke all on function public.kb_v15_vector_search(extensions.vector,integer) from public,anon;
revoke all on function public.kb_v15_terms_search(text[],integer) from public,anon;
grant execute on function public.kb_v15_vector_search(extensions.vector,integer) to authenticated;
grant execute on function public.kb_v15_terms_search(text[],integer) to authenticated;

-- Private privileged job claim. PUBLIC/anon/authenticated cannot execute this.
create or replace function public.kb_v15_claim_job()
returns table(id uuid,user_id uuid,document_id uuid,attempt_count integer)
language plpgsql volatile security definer set search_path=''
as $$
begin
 return query
 with candidate as (
   select j.id from public.kb_index_jobs j where j.status='pending'
   order by j.created_at asc for update skip locked limit 1
 )
 update public.kb_index_jobs j
 set status='processing',attempt_count=j.attempt_count+1,updated_at=now(),started_at=now(),error_code=null
 from candidate where j.id=candidate.id
 returning j.id,j.user_id,j.document_id,j.attempt_count;
end;
$$;
revoke all on function public.kb_v15_claim_job() from public,anon,authenticated;
grant execute on function public.kb_v15_claim_job() to service_role;

-- After applying, run EXPLAIN on both search functions, review RLS, indexes and advisors.
-- Existing V1.4 kb_chunks (384d), original files, AI messages, plan drafts remain unchanged.
