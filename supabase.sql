-- Yeni, boş bir Supabase projesinde bir kez çalıştır.
begin;

create table public.profiles (
    user_id uuid primary key default auth.uid() references auth.users on delete cascade,
    nickname text not null check (length(trim(nickname)) between 2 and 30),
    age int not null check (age between 1 and 120),
    gender text not null check (length(trim(gender)) between 1 and 30),
    height_cm numeric not null check (height_cm between 50 and 270),
    weight_kg numeric not null check (weight_kg between 10 and 600),
    target_kg numeric not null check (target_kg between 10 and 600),
    goal text not null check (goal in ('lose','maintain','gain')),
    check (age >= 18 or (goal <> 'lose' and target_kg >= weight_kg))
);

create table public.preferences (
    user_id uuid default auth.uid() references auth.users on delete cascade,
    kind text check (kind in ('like','dislike','allergy')),
    name text check (length(trim(name)) between 1 and 100),
    primary key (user_id, kind, name)
);

create table public.recipes (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users on delete cascade,
    name text not null check (length(trim(name)) between 1 and 120),
    ingredients jsonb not null check (jsonb_typeof(ingredients) = 'array' and jsonb_array_length(ingredients) > 0),
    instructions text not null check (length(trim(instructions)) between 1 and 5000),
    minutes int check (minutes > 0),
    kcal int check (kcal >= 0),
    protein_g numeric check (protein_g >= 0)
);

create table public.pantry (
    user_id uuid default auth.uid() references auth.users on delete cascade,
    name text check (length(trim(name)) between 1 and 100),
    grams numeric check (grams > 0),
    primary key (user_id, name)
);

create table public.workouts (
    user_id uuid default auth.uid() references auth.users on delete cascade,
    day_no int check (day_no between 1 and 7),
    activity text not null check (length(trim(activity)) between 1 and 300),
    duration text not null check (length(duration) <= 60),
    intensity text not null check (length(intensity) <= 60),
    primary key (user_id, day_no)
);

-- Her günün meals dizisinde dört öğün var. Aynı gün iki kez kaydedilemez.
create function public.valid_days(days jsonb) returns boolean
language sql immutable set search_path = '' as $$
    select case when jsonb_typeof(days) = 'array' then
        count(*) between 1 and 7
        and count(distinct d->>'day') = count(*)
        and bool_and(coalesce(
            (d->>'day') ~ '^[1-7]$' and jsonb_typeof(d->'meals') = 'array'
            and jsonb_array_length(d->'meals') = 4, false))
        else false end
    from jsonb_array_elements(case when jsonb_typeof(days) = 'array' then days else '[]'::jsonb end) as d;
$$;

create table public.plans (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users on delete cascade,
    days jsonb not null check (public.valid_days(days)),
    created_at timestamptz not null default now()
);

-- Paylaşım anında kopya alınır. Sonraki özel düzenlemeler yayımlanmaz.
create table public.shares (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users on delete cascade,
    nickname text not null,
    days jsonb not null check (public.valid_days(days))
);

create table public.reports (
    user_id uuid default auth.uid() references auth.users on delete cascade,
    share_id uuid references public.shares on delete cascade,
    reason text not null check (length(trim(reason)) between 1 and 500),
    primary key (user_id, share_id)
);

create table public.ai_usage (
    user_id uuid default auth.uid() references auth.users on delete cascade,
    usage_date date,
    requests int not null check (requests between 1 and 10),
    primary key (user_id, usage_date)
);

-- Önce otomatik izinleri kaldır, sonra gerekli işlemleri aç.
do $$
declare
    t text;
begin
    foreach t in array array['profiles','preferences','recipes','pantry','workouts',
                             'plans','shares','reports','ai_usage']
    loop
        execute format('alter table public.%I enable row level security', t);
        execute format('revoke all on public.%I from public, anon, authenticated', t);
        if t not in ('shares','reports','ai_usage') then
            execute format('grant select, insert, update, delete on public.%I to authenticated', t);
            execute format('create policy own_rows on public.%I for all to authenticated
                using (user_id = (select auth.uid()))
                with check (user_id = (select auth.uid()))', t);
        end if;
    end loop;
end $$;

grant select (id, nickname, days), delete on public.shares to authenticated;
create policy read_shares on public.shares for select to authenticated using (true);
create policy delete_own on public.shares for delete to authenticated
    using (user_id = (select auth.uid()));

grant insert on public.reports to authenticated;
create policy report_once on public.reports for insert to authenticated
    with check (user_id = (select auth.uid()));

grant select on public.ai_usage to authenticated;
create policy own_usage on public.ai_usage for select to authenticated
    using (user_id = (select auth.uid()));

-- Takma adı ve planı kullanıcıdan tekrar istemeden kendi kayıtlarından al.
create function public.share_plan(plan_id uuid) returns uuid
language plpgsql security definer set search_path = '' as $$
declare
    new_id uuid;
begin
    insert into public.shares (user_id, nickname, days)
    select p.user_id, f.nickname, p.days
    from public.plans p join public.profiles f on f.user_id = p.user_id
    where p.id = plan_id and p.user_id = auth.uid()
    returning id into new_id;
    if new_id is null then
        raise exception 'Profil veya plan bulunamadı.';
    end if;
    return new_id;
end $$;

-- İki sekme aynı anda istek yollasa da sınır aşılmaz.
create function public.take_ai_request() returns boolean
language plpgsql security definer set search_path = '' as $$
begin
    if auth.uid() is null then return false; end if;
    insert into public.ai_usage (user_id, usage_date, requests)
    values (auth.uid(), (now() at time zone 'Europe/Istanbul')::date, 1)
    on conflict (user_id, usage_date) do update
        set requests = ai_usage.requests + 1 where ai_usage.requests < 10;
    return found;
end $$;

revoke execute on function public.share_plan(uuid), public.take_ai_request(),
    public.valid_days(jsonb) from public, anon, authenticated;
grant execute on function public.share_plan(uuid), public.take_ai_request(),
    public.valid_days(jsonb) to authenticated;

create table public.programs (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null default auth.uid() references auth.users on delete cascade,
    title text not null check(length(trim(title)) between 1 and 90),
    entries jsonb not null check(jsonb_typeof(entries)='array' and jsonb_array_length(entries) between 1 and 28),
    created_at timestamptz not null default now()
);
alter table public.programs enable row level security;
revoke all on public.programs from public, anon, authenticated;
grant select, insert, delete on public.programs to authenticated;
create policy own_rows on public.programs for all to authenticated using (user_id=(select auth.uid())) with check (user_id=(select auth.uid()));

commit;

-- Beklenen sonuç 10 satır ve her satırda rls_acik = true.
select relname as tablo, relrowsecurity as rls_acik
from pg_class
where relnamespace = 'public'::regnamespace
  and relname in ('profiles','preferences','recipes','pantry','workouts',
                  'plans','shares','reports','ai_usage','programs')
order by relname;
