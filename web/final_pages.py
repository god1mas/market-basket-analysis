import re

from flask import render_template, request
from pymongo.errors import PyMongoError

from analytics_pages import display


def summary(database, key):
    doc = database.summaries.find_one({'_id': key})
    if doc is None:
        raise KeyError(key)
    return doc['data']


def recommendation(database, title, description):
    query = request.args.get('q', '').strip()[:80]
    code = request.args.get('code', '').strip().upper()[:80]
    model = summary(database, 'fpgrowth_summary')
    catalog = database.product_catalog
    total = catalog.count_documents({})
    filter_query = {}
    if query:
        term = re.escape(query)
        filter_query = {'$or': [
            {'stock_code': {'$regex': term, '$options': 'i'}},
            {'product_name': {'$regex': term, '$options': 'i'}}
        ]}
    matched = catalog.count_documents(filter_query)
    products = list(catalog.find(filter_query).sort([
        ('product_name', 1), ('stock_code', 1)
    ]).limit(30))
    if query:
        exact = catalog.find_one({'_id': query.upper()})
        if exact:
            products = [exact] + [p for p in products if p['_id'] != exact['_id']]
            products = products[:30]
    selected = catalog.find_one({'_id': code}) if code else None
    rules = []
    if selected:
        # A single selected product satisfies only a single-item antecedent.
        rules = list(database.association_rules.find({'antecedent': [code]}).sort([
            ('confidence', -1), ('lift', -1), ('_id', 1)
        ]))
    eligible = database.association_rules.find({'antecedent': {'$size': 1}}, {'antecedent': 1})
    eligible_codes = sorted({r['antecedent'][0] for r in eligible})
    quick_products = list(catalog.find({'_id': {'$in': eligible_codes}}).sort('product_name', 1))
    return render_template('recommendation.html', title=title, description=description,
                           query=query, code=code, selected=selected, rules=rules,
                           products=products, matched=matched, total=total,
                           quick_products=quick_products, model=model, display=display)


def experiments(database, title, description):
    parameters = list(database.experiments.find({'experiment_type': 'parameter'}).sort('_id', 1))
    scales = list(database.experiments.find({'experiment_type': 'scalability'}).sort('total_baskets', 1))
    runs = list(database.experiment_runs.find({}).sort([('experiment_id', 1), ('repetition', 1)]))
    verification = summary(database, 'experiment_verification')
    model = summary(database, 'fpgrowth_summary')
    if not parameters or not scales or not runs:
        raise KeyError('experiment data')
    base_support = model['min_support']
    base_confidence = model['min_confidence']
    support_rows = sorted((r for r in parameters if r['min_confidence'] == base_confidence), key=lambda r: r['min_support'])
    confidence_rows = sorted((r for r in parameters if r['min_support'] == base_support), key=lambda r: r['min_confidence'])
    full_size = max(r['total_baskets'] for r in scales)
    for r in scales:
        r['scale_label'] = f"{r['total_baskets'] / full_size:.0%}"
    chart_data = {
        'support': {'labels': [f"{r['min_support']:.0%}" for r in support_rows],
                    'itemsets': [r['frequent_itemsets'] for r in support_rows],
                    'rules': [r['association_rules'] for r in support_rows],
                    'time': [r['median_total_seconds'] for r in support_rows]},
        'confidence': {'labels': [f"{r['min_confidence']:.0%}" for r in confidence_rows],
                       'rules': [r['association_rules'] for r in confidence_rows]},
        'scale': {'labels': [r['scale_label'] for r in scales],
                  'time': [r['median_total_seconds'] for r in scales]}
    }
    return render_template('experiments.html', title=title, description=description,
                           parameters=parameters, scales=scales, runs=runs,
                           verification=verification, model=model, charts=chart_data,
                           display=display)


def about(database, title, description):
    overview = summary(database, 'eda_overview')
    cleaning = summary(database, 'cleaning_summary')
    model = summary(database, 'fpgrowth_summary')
    members = [
        ('Dimas Abdus Syukur', '24051204101'),
        ('Ziyad Zakirah Zain', '24051204207'),
        ('M Takhlis Griska Rafi', '24051204070'),
        ('Pniel Alfrado Salakay', '24051204092'),
    ]
    return render_template('about.html', title=title, description=description,
                           overview=overview, cleaning=cleaning, model=model,
                           members=members, display=display)


def render_final_pages(database, title, description):
    handlers = {
        'Product Recommendation': recommendation,
        'Evaluation & Experiments': experiments,
        'About Research': about,
    }
    try:
        return handlers[title](database, title, description)
    except (PyMongoError, KeyError, TypeError, ValueError):
        return render_template('unavailable.html', title=title,
                               description=description), 503
