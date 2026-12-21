-- 2026-12-21: NY Certificate of Authority approved. Rates checked against Publication 718 (effective March 1, 2025):
-- all 62 counties matched except Suffolk (8.625 -> 8.75). Yonkers city is 8.875 (rest of Westchester 8.375): set on its ZIPs.
-- Other cities with their own line in Pub 718 have the same rate as their county, so no ZIP overrides are needed.
update public.tax_rates set rate = 8.75, updated_at = now() where county = 'Suffolk';
update public.tax_zips set rate = 8.875 where zip in ('10701','10702','10703','10704','10705','10710');

-- place_order NY sales tax patch (written 2026-12-03). Does nothing while settings.tax_enabled = false.
do $patch$
declare d text := pg_get_functiondef('public.place_order(text,text,text,text,text,jsonb,text,text,jsonb,boolean,uuid)'::regprocedure); o text;
begin
  if position('v_tax_rate' in d) > 0 then return; end if;  -- already patched
  o := d;
  d := replace(d, 'v_quote public.shipping_quotes; v_sig text; v_service text;',
    'v_quote public.shipping_quotes; v_sig text; v_service text;
  v_tax int := 0; v_tax_rate numeric; v_tax_county text; v_phys int := 0; v_zip5 text;');
  if d = o then raise exception 'patch 1 failed'; end if; o := d;
  d := replace(d, '    v_total := v_total + v_price * v_qty;
  end loop;',
    '    v_total := v_total + v_price * v_qty;
    if not v_product.digital then v_phys := v_phys + v_price * v_qty; end if;
  end loop;');
  if d = o then raise exception 'patch 2 failed'; end if; o := d;
  d := replace(d, '  -- optional card processing fee (set in Settings; 0 = none)',
    '  -- NY sales tax (settings.tax_enabled): physical items after their share of the discount, plus shipping.
  -- Local pickup uses the pickup county; orders shipped to NY use the county of the ZIP. PDFs and other states: none.
  if coalesce(v_s.tax_enabled, false) and v_phys > 0 then
    if v_fulfill = ''pickup'' then
      v_tax_county := v_s.tax_pickup_county;
      select rate into v_tax_rate from public.tax_rates where county = v_tax_county;
      v_tax_rate := coalesce(v_tax_rate, v_s.tax_default_rate);
    elsif v_fulfill = ''shipping'' and v_addr->>''country'' = ''US'' and upper(btrim(coalesce(v_addr->>''state'', ''''))) in (''NY'', ''NEW YORK'', ''N.Y.'') then
      v_zip5 := left(regexp_replace(v_addr->>''zip'', ''\D'', '''', ''g''), 5);
      select coalesce(z.rate, r.rate), z.county into v_tax_rate, v_tax_county
        from public.tax_zips z left join public.tax_rates r on r.county = z.county where z.zip = v_zip5;
      v_tax_rate := coalesce(v_tax_rate, v_s.tax_default_rate);
    end if;
    if coalesce(v_tax_rate, 0) > 0 then
      v_tax := round((v_phys - v_discount * v_phys / greatest(v_total, 1)::numeric + v_ship) * v_tax_rate / 100.0)::int;
    end if;
  end if;
  -- optional card processing fee (set in Settings; 0 = none)');
  if d = o then raise exception 'patch 3 failed'; end if; o := d;
  d := replace(d, 'v_fee := round((v_total - v_discount + v_ship) * coalesce', 'v_fee := round((v_total - v_discount + v_ship + v_tax) * coalesce');
  if d = o then raise exception 'patch 4 failed'; end if; o := d;
  d := replace(d, 'when coalesce(p_pay_full, false) then v_total - v_discount + v_ship + v_fee', 'when coalesce(p_pay_full, false) then v_total - v_discount + v_ship + v_tax + v_fee');
  if d = o then raise exception 'patch 5 failed'; end if; o := d;
  d := replace(d, 'else ceil((v_total - v_discount + v_ship + v_fee) * v_s.deposit_percent', 'else ceil((v_total - v_discount + v_ship + v_tax + v_fee) * v_s.deposit_percent');
  if d = o then raise exception 'patch 6 failed'; end if; o := d;
  d := replace(d, 'total_cents = v_total - v_discount + v_ship + v_fee, card_fee_cents = v_fee,',
    'total_cents = v_total - v_discount + v_ship + v_tax + v_fee, card_fee_cents = v_fee, tax_cents = v_tax, tax_rate = case when v_tax > 0 then v_tax_rate end, tax_county = case when v_tax > 0 then v_tax_county end,');
  if d = o then raise exception 'patch 7 failed'; end if; o := d;
  d := replace(d, '''total_cents'', v_total - v_discount + v_ship + v_fee, ''card_fee_cents'', v_fee,',
    '''total_cents'', v_total - v_discount + v_ship + v_tax + v_fee, ''card_fee_cents'', v_fee, ''tax_cents'', v_tax,');
  if d = o then raise exception 'patch 8 failed'; end if;
  execute d;
end
$patch$;
