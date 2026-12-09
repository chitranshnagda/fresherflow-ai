-- Run as the Supabase project owner. This bucket is private.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('fresherflow-resumes', 'fresherflow-resumes', false, 5242880, array['application/pdf'])
on conflict (id) do update set public = false, file_size_limit = 5242880,
    allowed_mime_types = array['application/pdf'];

drop policy if exists "fresherflow resume read" on storage.objects;
drop policy if exists "fresherflow resume upload" on storage.objects;
drop policy if exists "fresherflow resume replace" on storage.objects;
drop policy if exists "fresherflow resume delete" on storage.objects;

create policy "fresherflow resume read" on storage.objects for select to authenticated
using (bucket_id = 'fresherflow-resumes' and name = ((select auth.uid())::text || '/resume.pdf'));

create policy "fresherflow resume upload" on storage.objects for insert to authenticated
with check (bucket_id = 'fresherflow-resumes' and name = ((select auth.uid())::text || '/resume.pdf'));

create policy "fresherflow resume replace" on storage.objects for update to authenticated
using (bucket_id = 'fresherflow-resumes' and name = ((select auth.uid())::text || '/resume.pdf'))
with check (bucket_id = 'fresherflow-resumes' and name = ((select auth.uid())::text || '/resume.pdf'));

create policy "fresherflow resume delete" on storage.objects for delete to authenticated
using (bucket_id = 'fresherflow-resumes' and name = ((select auth.uid())::text || '/resume.pdf'));
