"""A compact MCP representation. The digest identifies the complete stored revision."""
TOOLS = frozenset('''p1_buyer_turn p1_create_case p1_get_case p1_apply_requirements
p1_search_offers p1_capture_source p1_bind_observations p1_evaluate p1_import_case
p1_edit_offer_requirement p1_submit_evidence'''.split())


def input_schema(schema):
    """Decorate each input branch without changing any registered store schema."""
    if 'oneOf' in schema:
        return {**schema, 'oneOf':[input_schema(s) for s in schema['oneOf']]}
    view = {'type':'string', 'enum':['chat'],
            'description':'Set to chat for conversations. Omission returns full private case data.'}
    return {**schema, 'properties':{**schema['properties'], 'response_view':view}}


def keep(row, names):
    return {k:row[k] for k in names.split() if k in row}


def card(row):
    result = keep(row, '''offer_id product_id variant_id title seller captured_at price
                        currency origin url fit fit_label buyer_reasons buyer_finding next_action evidence_note work_evidence used_risk''')
    result['checks'] = [keep(c, 'id meaning predicate required unit state source_conflict')
                        for c in row.get('checks', [])]
    for item, source in zip(result['checks'], row.get('checks', [])):
        if source.get('unit') == 'g' and all(type(v) in (int, float) for v in source.get('observed', [])):
            item['observed'] = list(source.get('observed', []))
    result['economics'] = [keep(a, 'mechanism policy state label reason') for a in row.get('economics', [])]
    if row.get('reported'):
        report = row['reported']
        record = report.get('record', {})
        result['reported'] = {**keep(report,'document_sha256'),
                              'record':{**keep(record,'day_wib'),
                                        'quote':keep(record.get('quote') or {}, 'shipping')}}
    return result


def compact(row):
    """No intake documents, observation payloads, original turns or request history."""
    result = keep(row, 'case_id revision_id parent_revision_id result_digest status history')
    view = row['decision_view']
    choice = row.get('state', {}).get('mode_choice')
    if choice:
        result['mode_choice'] = keep(choice,'approach mechanisms source recommended reason')
    result.update(response_view='chat', historical=bool(row.get('state', {}).get('legacy')),
                  decision_view={**keep(view,'status next_action'), 'cards':[card(c) for c in view['cards']]},
                  requirements=[keep(r,'id field value predicate unit importance origin')
                                for r in row.get('requirements', []) if r.get('active')],
                  mechanism_results=[keep(m,'offer_id mechanism state requested recommended executed outward_decision')
                                     for m in row.get('mechanism_results',[])])
    cmp = row.get('comparison') or {}
    summary = keep(cmp,'headline ordering caveat next_action')
    if 'criterion' in cmp:
        rule = cmp['criterion']
        summary['criterion'] = keep(rule, 'text turn pending previous_revision')
        summary['criterion']['weights'] = [keep(r, 'offer_id actual limit state text') for r in rule['weights']]
    review = cmp.get('cpu_review')
    if review:
        # Measurement URLs and raw attachments stay in the full private revision.
        summary['cpu_review'] = keep(review, 'status basis action check_first reversal threshold_points purchase_clearance missing')
        summary['cpu_review']['rows'] = [keep(r,'offer_id sku raw factor adjusted price points_per_million')
                                         for r in review.get('rows', [])]
    summary['offers'] = [keep(o,'offer_id short_title driver action') for o in cmp.get('offers', [])]
    for key,fields in (
        ('item_difference','basis text currency'),
        ('value_brief','version explanation next_action'),
        ('evidence_request','mode title reason offer_id body template'),
        ('delivered_value','version reason headline action price product unit break_even inspect_first execution purchase_clearance'),
        ('shortlist','version headline action inspect_first execution purchase_clearance')
    ):
        raw = cmp.get(key)
        if not raw:
            continue
        obj = summary[key] = keep(raw, fields)
        if raw.get('latest_correction'):
            obj['latest_correction'] = keep(raw['latest_correction'],'text')
        if key=='evidence_request':
            obj['excluded'] = [keep(x,'offer_id label reason') for x in raw.get('excluded',[])]
        if key=='shortlist':
            obj['rows'] = [keep(x,'offer_id label total status condition work_note reason details')
                           for x in raw['rows']]
        if key=='delivered_value':
            obj['refs'] = {k:keep(raw['refs'][k],'offer_id') for k in ('new','used') if k in raw.get('refs',{})}
    result['comparison'] = summary
    return result
