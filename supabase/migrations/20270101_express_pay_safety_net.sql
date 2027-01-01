-- Safety net for express checkout: if a customer pays but loses their connection before the website hears back,
-- ask Stripe again every 5 minutes (only when there is such an order), so it is marked paid and the alert goes out.
create extension if not exists pg_cron;
select cron.schedule('express-pay-safety-net', '*/5 * * * *', $job$
  select net.http_post(
    url := 'https://vujfyzsbuagarlhtyebs.supabase.co/functions/v1/express-pay',
    body := jsonb_build_object('action', 'confirm', 'payment_intent', o.stripe_session_id),
    headers := '{"Content-Type":"application/json"}'::jsonb)
  from (select stripe_session_id from public.orders
        where payment_status = 'unpaid' and stripe_session_id like 'pi\_%'
          and created_at between now() - interval '2 days' and now() - interval '2 minutes'
        order by created_at desc limit 20) o
$job$);
