/**
 * Vercel Serverless API for Discount and Promotion Impact Analysis.
 * Reads the audited FY 2025 Star Schema CSVs from ../data/processed/ using
 * Node.js built-in modules for instant, zero-dependency serverless execution.
 */

const fs = require('fs');
const path = require('path');

const PROC_DIR = path.join(__dirname, '..', 'data', 'processed');

const BAND_ORDER = [
  '0% (No Discount)',
  '1% - 15% (Light)',
  '16% - 25% (Moderate)',
  '26%+ (Deep Discount)',
];

function assignBand(disc) {
  if (disc === 0) return '0% (No Discount)';
  if (disc <= 15) return '1% - 15% (Light)';
  if (disc <= 25) return '16% - 25% (Moderate)';
  return '26%+ (Deep Discount)';
}

function parseCsvLine(line) {
  const out = [];
  let cur = '';
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === ',' && !inQuotes) {
      out.push(cur);
      cur = '';
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out;
}

function loadCsv(name) {
  const raw = fs.readFileSync(path.join(PROC_DIR, name), 'utf8');
  const lines = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n').filter(Boolean);
  if (lines.length === 0) return [];
  const headers = parseCsvLine(lines[0]);
  return lines.slice(1).map((line) => {
    const vals = parseCsvLine(line);
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = vals[idx] !== undefined ? vals[idx] : '';
    });
    return obj;
  });
}

function loadJson(name) {
  return JSON.parse(fs.readFileSync(path.join(PROC_DIR, name), 'utf8'));
}

let CACHE = null;

function getDataset() {
  if (CACHE) return CACHE;

  const dimDate = new Map();
  for (const r of loadCsv('dim_date.csv')) {
    dimDate.set(Number(r.date_key), r);
  }
  const dimProduct = new Map();
  for (const r of loadCsv('dim_product.csv')) {
    dimProduct.set(r.product_id, r);
  }
  const dimPromo = new Map();
  for (const r of loadCsv('dim_promotion.csv')) {
    dimPromo.set(r.promo_id, r);
  }

  const dq = loadJson('data_quality_metrics.json');
  const eda = loadJson('eda_metrics.json');
  const outlierDates = new Set((dq.outlier_days || []).map((d) => d.order_date));

  const fact = loadCsv('fact_sales_clean.csv').map((row) => {
    const dk = Number(row.date_key);
    const dInfo = dimDate.get(dk) || {};
    const pInfo = dimProduct.get(row.product_id) || {};
    const prInfo = dimPromo.get(row.promo_id) || {};
    const discPct = Number(row.discount_pct);
    const netAmt = Number(row.net_amount);
    const gp = Number(row.gross_profit);
    return {
      transaction_id: row.transaction_id,
      order_date: row.order_date,
      month_num: Number(dInfo.month_num || 0),
      month_name: dInfo.month_name || '',
      product_id: row.product_id,
      product_name: pInfo.product_name || row.product_id,
      category: row.category,
      region: row.region,
      channel: row.channel,
      promo_id: row.promo_id,
      promo_name: prInfo.promo_name || row.promo_id,
      quantity: Number(row.quantity),
      unit_price: Number(row.unit_price),
      discount_flag: Number(row.discount_flag),
      discount_pct: discPct,
      discount_band: assignBand(discPct),
      gross_amount: Number(row.gross_amount),
      discount_amount: Number(row.discount_amount),
      net_amount: netAmt,
      gross_profit: gp,
      margin_pct: netAmt ? Number(((gp / netAmt) * 100).toFixed(2)) : 0,
      is_overlap_promo_day: Number(row.is_overlap_promo_day),
      is_outlier_day: outlierDates.has(row.order_date) ? 1 : 0,
    };
  });

  const daily = loadCsv('daily_promo_vs_baseline.csv').map((r) => ({
    ...r,
    net_revenue: Number(r.net_revenue),
    gross_profit: Number(r.gross_profit),
    is_promo_calendar_day: Number(r.is_promo_calendar_day),
    is_zero_sales_day: Number(r.is_zero_sales_day),
    is_outlier_day: Number(r.is_outlier_day),
    tx_count: Number(r.tx_count),
  }));

  const uplift = loadCsv('promotion_uplift_summary.csv').map((r) => ({
    ...r,
    planned_discount_pct: Number(r.planned_discount_pct),
    promo_tx_net_revenue: Number(r.promo_tx_net_revenue),
    promo_tx_gross_profit: Number(r.promo_tx_gross_profit),
    pre_avg_daily_net: Number(r.pre_avg_daily_net),
    during_avg_daily_net: Number(r.during_avg_daily_net),
    post_avg_daily_net: Number(r.post_avg_daily_net),
    uplift_vs_pre_pct: Number(r.uplift_vs_pre_pct),
    uplift_outlier_excluded_pct: Number(r.uplift_outlier_excluded_pct),
    profit_uplift_vs_pre_pct: Number(r.profit_uplift_vs_pre_pct),
    post_hangover_vs_pre_pct: Number(r.post_hangover_vs_pre_pct),
    incremental_revenue_vs_pre: Number(r.incremental_revenue_vs_pre),
    duration_days: Number(r.duration_days),
    promo_tx_count: Number(r.promo_tx_count),
    promo_tx_units: Number(r.promo_tx_units),
    zero_sales_days_in_window: Number(r.zero_sales_days_in_window),
    outlier_days_in_window: Number(r.outlier_days_in_window),
    overlap_days_in_window: Number(r.overlap_days_in_window),
  }));

  const quarantined = loadCsv('quarantined_rows.csv');

  CACHE = { fact, daily, uplift, quarantined, dq, eda };
  return CACHE;
}

const r2 = (v) => Number(v.toFixed(2));

function toSet(val) {
  if (val === undefined) return null;
  return new Set(Array.isArray(val) ? val : [val]);
}

function computeAnalytics(query) {
  const ds = getDataset();
  const fact = ds.fact;

  const startDate = query.start_date || '2025-01-01';
  const endDate = query.end_date || '2025-12-31';
  const categories = toSet(query.category);
  const regions = toSet(query.region);
  const channels = toSet(query.channel);
  const bands = toSet(query.band);
  const excludeOutliers = query.exclude_outliers === '1';
  const search = (query.search || '').trim().toLowerCase();

  const filtered = fact.filter((r) =>
    r.order_date >= startDate &&
    r.order_date <= endDate &&
    (!categories || categories.has(r.category)) &&
    (!regions || regions.has(r.region)) &&
    (!channels || channels.has(r.channel)) &&
    (!bands || bands.has(r.discount_band)) &&
    (!excludeOutliers || r.is_outlier_day === 0)
  );

  let totalNet = 0;
  let totalGross = 0;
  let totalDisc = 0;
  let totalProfit = 0;
  let totalUnits = 0;
  let sumDiscAll = 0;
  let sumDiscOnly = 0;
  let discCount = 0;

  for (const r of filtered) {
    totalNet += r.net_amount;
    totalGross += r.gross_amount;
    totalDisc += r.discount_amount;
    totalProfit += r.gross_profit;
    totalUnits += r.quantity;
    sumDiscAll += r.discount_pct;
    if (r.discount_flag === 1) {
      discCount += 1;
      sumDiscOnly += r.discount_pct;
    }
  }
  const totalOrders = filtered.length;

  const kpis = {
    total_net_sales: r2(totalNet),
    total_gross_revenue: r2(totalGross),
    total_discount_cost: r2(totalDisc),
    total_gross_profit: r2(totalProfit),
    blended_margin_pct: totalNet ? r2((totalProfit / totalNet) * 100) : 0,
    total_orders: totalOrders,
    total_units: totalUnits,
    avg_discount_pct_all: totalOrders ? r2(sumDiscAll / totalOrders) : 0,
    avg_discount_pct_discounted_only: discCount ? r2(sumDiscOnly / discCount) : 0,
    effective_discount_depth_pct: totalGross ? r2((totalDisc / totalGross) * 100) : 0,
    discounted_orders: discCount,
    pearson_r_discount_vs_margin: ds.eda.kpis.pearson_r_discount_vs_margin,
  };

  // Monthly
  const monthMap = new Map();
  for (const r of filtered) {
    const key = `${String(r.month_num).padStart(2, '0')}_${r.month_name}`;
    if (!monthMap.has(key)) {
      monthMap.set(key, {
        month_num: r.month_num,
        month_name: r.month_name,
        net_sales: 0,
        gross_profit: 0,
        promo_net: 0,
        baseline_net: 0,
      });
    }
    const m = monthMap.get(key);
    m.net_sales += r.net_amount;
    m.gross_profit += r.gross_profit;
    if (r.discount_flag === 1) m.promo_net += r.net_amount;
    else m.baseline_net += r.net_amount;
  }
  const monthly = Array.from(monthMap.values())
    .sort((a, b) => a.month_num - b.month_num)
    .map((m) => ({
      ...m,
      net_sales: r2(m.net_sales),
      gross_profit: r2(m.gross_profit),
      promo_net: r2(m.promo_net),
      baseline_net: r2(m.baseline_net),
    }));

  // Category
  const catMap = new Map();
  for (const r of filtered) {
    if (!catMap.has(r.category)) catMap.set(r.category, { net_sales: 0, gross_profit: 0, orders: 0 });
    const c = catMap.get(r.category);
    c.net_sales += r.net_amount;
    c.gross_profit += r.gross_profit;
    c.orders += 1;
  }
  const category_perf = Array.from(catMap.entries())
    .map(([category, v]) => ({
      category,
      net_sales: r2(v.net_sales),
      gross_profit: r2(v.gross_profit),
      orders: v.orders,
      margin_pct: v.net_sales ? r2((v.gross_profit / v.net_sales) * 100) : 0,
    }))
    .sort((a, b) => a.net_sales - b.net_sales);

  // Regional & Channel
  const rcMap = new Map();
  for (const r of filtered) {
    const k = `${r.region}|${r.channel}`;
    if (!rcMap.has(k)) rcMap.set(k, { region: r.region, channel: r.channel, net_sales: 0, gross_profit: 0 });
    const rc = rcMap.get(k);
    rc.net_sales += r.net_amount;
    rc.gross_profit += r.gross_profit;
  }
  const regional_channel = Array.from(rcMap.values())
    .sort((a, b) => `${a.region}|${a.channel}`.localeCompare(`${b.region}|${b.channel}`))
    .map((v) => ({ ...v, net_sales: r2(v.net_sales), gross_profit: r2(v.gross_profit) }));

  // Discount bands
  const bandMap = new Map();
  for (const r of filtered) {
    if (!bandMap.has(r.discount_band)) bandMap.set(r.discount_band, { orders: 0, net_sales: 0, discount_cost: 0, gross_profit: 0 });
    const b = bandMap.get(r.discount_band);
    b.orders += 1;
    b.net_sales += r.net_amount;
    b.discount_cost += r.discount_amount;
    b.gross_profit += r.gross_profit;
  }
  const discount_bands = BAND_ORDER.filter((b) => bandMap.has(b)).map((bname) => {
    const v = bandMap.get(bname);
    return {
      discount_band: bname,
      orders: v.orders,
      net_sales: r2(v.net_sales),
      discount_cost: r2(v.discount_cost),
      gross_profit: r2(v.gross_profit),
      margin_pct: v.net_sales ? r2((v.gross_profit / v.net_sales) * 100) : 0,
    };
  });

  // Discounted vs Non-Discounted
  const compMap = {
    Discounted: { orders: 0, net_sales: 0, gross_profit: 0 },
    'Non-Discounted': { orders: 0, net_sales: 0, gross_profit: 0 },
  };
  for (const r of filtered) {
    const k = r.discount_flag === 1 ? 'Discounted' : 'Non-Discounted';
    compMap[k].orders += 1;
    compMap[k].net_sales += r.net_amount;
    compMap[k].gross_profit += r.gross_profit;
  }
  const disc_vs_non = Object.entries(compMap).map(([status, v]) => ({
    status,
    orders: v.orders,
    avg_order: v.orders ? r2(v.net_sales / v.orders) : 0,
    net_sales: r2(v.net_sales),
    gross_profit: r2(v.gross_profit),
    margin_pct: v.net_sales ? r2((v.gross_profit / v.net_sales) * 100) : 0,
  }));

  // SKUs
  const skuMap = new Map();
  for (const r of filtered) {
    if (!skuMap.has(r.product_id)) {
      skuMap.set(r.product_id, {
        product_id: r.product_id,
        product_name: r.product_name,
        category: r.category,
        orders: 0,
        units: 0,
        gross: 0,
        disc: 0,
        net: 0,
        profit: 0,
      });
    }
    const s = skuMap.get(r.product_id);
    s.orders += 1;
    s.units += r.quantity;
    s.gross += r.gross_amount;
    s.disc += r.discount_amount;
    s.net += r.net_amount;
    s.profit += r.gross_profit;
  }
  const skus = Array.from(skuMap.values())
    .map((v) => ({
      product_id: v.product_id,
      product_name: v.product_name,
      category: v.category,
      orders: v.orders,
      units: v.units,
      net_sales: r2(v.net),
      gross_profit: r2(v.profit),
      margin_pct: v.net ? r2((v.profit / v.net) * 100) : 0,
      eff_discount_pct: v.gross ? r2((v.disc / v.gross) * 100) : 0,
    }))
    .sort((a, b) => b.net_sales - a.net_sales);

  const daily_filtered = ds.daily.filter(
    (d) => d.order_date >= startDate && d.order_date <= endDate && (!excludeOutliers || d.is_outlier_day === 0)
  );

  const txRows = search
    ? filtered.filter(
        (r) =>
          r.transaction_id.toLowerCase().includes(search) ||
          r.product_name.toLowerCase().includes(search) ||
          r.promo_id.toLowerCase().includes(search)
      )
    : filtered;

  const zero_days = ds.daily
    .filter((d) => d.is_zero_sales_day === 1)
    .map((d) => ({
      order_date: d.order_date,
      day_name: d.day_name,
      is_promo_calendar_day: d.is_promo_calendar_day,
      primary_calendar_promo_id: d.primary_calendar_promo_id,
      tx_count: d.tx_count,
      net_revenue: d.net_revenue,
    }));

  const overlap_rows = fact.filter((r) => r.is_overlap_promo_day === 1).slice(0, 15);

  return {
    kpis,
    meta: {
      total_fact_rows: fact.length,
      filtered_rows: filtered.length,
      search_match_rows: txRows.length,
    },
    monthly,
    category_perf,
    regional_channel,
    discount_bands,
    disc_vs_non,
    skus,
    uplift: ds.uplift,
    daily: daily_filtered,
    dq: ds.dq,
    zero_days,
    overlap_rows,
    quarantined: ds.quarantined,
    transactions: txRows.slice(0, 200),
  };
}

module.exports = (req, res) => {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');

  const parsedUrl = new URL(req.url, 'http://localhost');
  if (parsedUrl.pathname.endsWith('/health')) {
    const ds = getDataset();
    res.status(200).json({
      status: 'ok',
      rows: ds.fact.length,
      net_revenue: ds.eda.kpis.total_net_sales,
    });
    return;
  }

  try {
    const query = {};
    for (const [k, v] of parsedUrl.searchParams.entries()) {
      if (query[k] === undefined) query[k] = v;
      else if (Array.isArray(query[k])) query[k].push(v);
      else query[k] = [query[k], v];
    }
    const payload = computeAnalytics(query);
    res.status(200).json(payload);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
};
