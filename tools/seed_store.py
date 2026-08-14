#!/usr/bin/env python3
"""Seed the Purelane dev store from the prototype's design assets.

Creates, in order:
  1. Metafield definitions (custom.badge / custom.rating / custom.reviews)
  2. Metaobject definition purelane_review + 5 review entries
  3. 14 products with the prototype artwork as PNGs, incl. edge cases:
     - one sold out (inventory 0)        -> purelane-kitchen-tap-duo
     - one with no image                 -> purelane-fabric-conditioner
     - one with a very long title        -> purelane-floor-cleaner
  4. A "Bestsellers" custom collection with every product
Prints a handle->id map for wiring the homepage template afterwards.

Usage: SHOPIFY_TOKEN=<admin token> python3 tools/seed_store.py
Idempotent-ish: definitions/creations are skipped when they already exist.
"""
import base64
import json
import os
import subprocess
import sys
import urllib.request

STORE = 'ezzzgv-sg'
VER = '2026-07'
TOKEN = os.environ.get('SHOPIFY_TOKEN', '')
if not TOKEN:
    sys.exit('SHOPIFY_TOKEN env var not set')

ARTS = ['kbtl', 'tbtl', 'mbtl', 'kitchen', 'tap', 'metal', 'wm', 'dish',
        'laundry', 'floor', 'toilet', 'handwash', 'eraser', 'combo2']

# (handle, title, art, price, compare, badge, rating, reviews, sold_out, no_image)
PRODUCTS = [
    ('purelane-multi-surface-250ml', 'Multi-Surface Cleaner 250ml', 'kbtl', '200.00', '299.00', 'Best value', '4.8', 410, False, False),
    ('purelane-multi-surface-1l', 'Multi-Surface Cleaner 1L', 'tbtl', '299.00', '399.00', 'Bestseller', '4.8', 390, False, False),
    ('purelane-multi-surface-5l', 'Multi-Surface Cleaner 5L', 'mbtl', '499.00', '799.00', '', '4.9', 210, False, False),
    ('purelane-kitchen-cleaner', 'Foaming Kitchen Cleaner', 'kitchen', '299.00', '399.00', 'Bestseller', '4.8', 1240, False, False),
    ('purelane-dishwash-gel', 'Organic Dishwash Liquid Gel', 'dish', '299.00', '399.00', 'New', '4.9', 860, False, False),
    ('purelane-tap-cleaner', 'Tap Cleaner & Limescale Remover', 'tap', '299.00', '399.00', 'Bestseller', '4.8', 710, False, False),
    ('purelane-laundry-detergent', 'Non-Toxic Laundry Detergent', 'laundry', '299.00', '399.00', '', '4.8', 980, False, False),
    ('purelane-fabric-conditioner', 'Fabric Conditioner', None, '249.00', '349.00', '', '4.6', 540, False, True),
    ('purelane-machine-cleaner', 'Machine Cleaner Powder', 'wm', '249.00', '349.00', '', '4.7', 430, False, False),
    ('purelane-floor-cleaner', 'Purelane Natural Herbal Floor Cleaner with Citronella & Eucalyptus Essential Oils for Hard Floors, Tiles, Marble and Stone, Plant-Based, Non-Toxic and Biodegradable, Safe for Kids & Pets, 1 Litre Refill Pack', 'floor', '299.00', '399.00', '', '4.8', 620, False, False),
    ('purelane-toilet-cleaner', 'Non-Toxic Toilet Cleaner', 'toilet', '299.00', '399.00', '', '4.7', 590, False, False),
    ('purelane-liquid-handwash', 'Liquid Handwash', 'handwash', '249.00', '349.00', 'New', '4.9', 770, False, False),
    ('purelane-magic-eraser', 'Magic Eraser Sponge', 'eraser', '199.00', '299.00', '', '4.5', 330, False, False),
    ('purelane-kitchen-tap-duo', 'Kitchen & Tap Duo Pack', 'combo2', '499.00', '598.00', 'Bundle', '4.9', 150, True, False),
]

# (title, body, author, rating, product_handle)
REVIEWS = [
    ('Works like a charm', "Finally an eco option that cleans as well as the chemical detergent I used for years, and it smells better.", 'Anita', 5, 'purelane-laundry-detergent'),
    ('Best dishwash ever', "Our old dishwash left my help with dry, cracked skin. That stopped completely after we switched.", 'Priya', 5, 'purelane-dishwash-gel'),
    ('Great product, great packaging', 'Very soft on hands with a lovely fragrance, and it feels good to be using far less plastic.', 'Sunita', 5, 'purelane-liquid-handwash'),
    ('Dog friendly', "We switched because chemical floor cleaners were setting off my dog's allergies. No reactions since.", 'Rohit S.', 5, 'purelane-floor-cleaner'),
    ('Sparkling taps again', 'Hard water had ruined our bathroom fittings. Two sprays and the scale wipes straight off, no scrubbing.', 'Verified buyer', 5, 'purelane-tap-cleaner'),
]


def gql(query, variables=None):
    req = urllib.request.Request(
        f'https://{STORE}.myshopify.com/admin/api/{VER}/graphql.json',
        data=json.dumps({'query': query, 'variables': variables or {}}).encode(),
        headers={'X-Shopify-Access-Token': TOKEN, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def rest(path, data=None, method=None):
    req = urllib.request.Request(
        f'https://{STORE}.myshopify.com/admin/api/{VER}/{path}',
        data=json.dumps(data).encode() if data is not None else None,
        headers={'X-Shopify-Access-Token': TOKEN, 'Content-Type': 'application/json'},
        method=method or ('POST' if data is not None else 'GET'))
    with urllib.request.urlopen(req) as r:
        body = r.read()
        return json.loads(body) if body else {}


def rasterize(key):
    """SVG art -> PNG (Shopify product images can't be SVG)."""
    out = f'/tmp/purelane-art/{key}.png'
    subprocess.run(['convert', '-background', 'none',
                    f'assets/purelane-art-{key}.svg', '-resize', '800x',
                    '-depth', '8', '-strip', out], check=True)
    with open(out, 'rb') as f:
        return base64.b64encode(f.read()).decode()


def main():
    print('== metafield definitions ==')
    for key, mtype in [('badge', 'single_line_text_field'),
                       ('rating', 'number_decimal'),
                       ('reviews', 'number_integer')]:
        res = gql('''
          mutation($key: String!, $mtype: MetafieldDefinitionType!) {
            metafieldDefinitionCreate(definition: {
              key: $key, namespace: "custom", ownerType: PRODUCT,
              name: $key, type: $mtype
            }) { userErrors { field message } createdDefinition { key } }
          }''', {'key': key, 'mtype': mtype})
        errs = res['data']['metafieldDefinitionCreate']['userErrors']
        status = 'ok' if not errs else f'error: {errs}'
        print(f'  custom.{key}: {status}')

    print('== metaobject definition purelane_review ==')
    res = gql('''
      mutation {
        metaobjectDefinitionCreate(definition: {
          name: "Review", type: "purelane_review",
          access: {read: PUBLIC_READ, admin: PUBLIC_READ, storefront: PUBLIC_READ},
          fieldDefinitions: [
            {key: "rating", name: "Rating", required: false,
             type: {type: "number_integer", name: "Number (integer)"}},
            {key: "title", name: "Title", required: false,
             type: {type: "single_line_text_field", name: "Single line text"}},
            {key: "body", name: "Body", required: false,
             type: {type: "multi_line_text_field", name: "Multi-line text"}},
            {key: "author", name: "Author", required: false,
             type: {type: "single_line_text_field", name: "Single line text"}},
            {key: "product", name: "Product", required: false,
             type: {type: "product_reference", name: "Product reference"}}
          ]
        }) { userErrors { field message } metaobjectDefinition { type } }
      }''')
    errs = res['data']['metaobjectDefinitionCreate']['userErrors']
    print(f'  purelane_review: {"ok" if not errs else f"error: {errs}"}')

    print('== products ==')
    location = rest('locations.json')['locations'][0]['id']
    handle_ids = {}
    for (handle, title, art, price, compare, badge, rating,
         reviews, sold_out, no_image) in PRODUCTS:
        try:
            existing = rest(f'products.json?handle={handle}')['products']
        except urllib.error.HTTPError:
            existing = []
        if existing:
            pid = existing[0]['id']
            print(f'  {handle}: exists ({pid})')
        else:
            payload = {
                'product': {
                    'title': title,
                    'body_html': f'<p>{title} — plant-based, non-toxic Purelane homecare.</p>',
                    'vendor': 'Purelane',
                    'product_type': 'Homecare',
                    'status': 'active',
                    'variants': [{
                        'price': price,
                        'compare_at_price': compare,
                        'sku': handle.upper(),
                        'inventory_management': 'shopify',
                        'inventory_policy': 'deny',
                        'requires_shipping': True,
                        'taxable': True,
                    }],
                }
            }
            if art and not no_image:
                payload['product']['images'] = [{
                    'attachment': rasterize(art),
                    'filename': f'{art}.png',
                    'alt': title,
                }]
            pid = rest('products.json', payload)['product']['id']
            print(f'  {handle}: created ({pid})')
        handle_ids[handle] = pid

        # inventory level (0 -> sold out)
        iid = rest(f'products/{pid}.json')['product']['variants'][0]['inventory_item_id']
        rest('inventory_levels/set.json',
             {'location_id': location, 'inventory_item_id': iid,
              'available': 0 if sold_out else 100})
        print(f'    inventory: {0 if sold_out else 100}')

        # metafields
        for mkey, mtype, mval in [('badge', 'single_line_text_field', badge),
                                  ('rating', 'number_decimal', rating),
                                  ('reviews', 'number_integer', str(reviews))]:
            if not mval:
                continue
            rest(f'products/{pid}/metafields.json',
                 {'metafield': {'namespace': 'custom', 'key': mkey,
                                'type': mtype, 'value': mval}})
        print(f'    metafields: badge={badge or "-"} rating={rating} reviews={reviews}')

    print('== review metaobjects ==')
    for (title, body, author, rating, product_handle) in REVIEWS:
        res = gql('''
          mutation($title: String!, $body: String!, $author: String!,
                   $rating: String!, $product: String!) {
            metaobjectCreate(metaobject: {
              type: "purelane_review",
              fields: [
                {key: "rating", value: $rating},
                {key: "title", value: $title},
                {key: "body", value: $body},
                {key: "author", value: $author},
                {key: "product", value: $product}
              ]
            }) { userErrors { field message } metaobject { id } }
          }''', {
            'title': title, 'body': body, 'author': author,
            'rating': str(rating),
            'product': f'gid://shopify/Product/{handle_ids[product_handle]}',
        })
        errs = res['data']['metaobjectCreate']['userErrors']
        print(f'  "{title}": {"ok" if not errs else f"error: {errs}"}')

    print('== collection Bestsellers ==')
    try:
        coll = rest('custom_collections.json?handle=bestsellers')['custom_collections']
    except urllib.error.HTTPError:
        coll = []
    if coll:
        cid = coll[0]['id']
        print(f'  exists ({cid})')
    else:
        cid = rest('custom_collections.json',
                   {'custom_collection': {'title': 'Bestsellers'}})['custom_collection']['id']
        print(f'  created ({cid})')
    for pid in handle_ids.values():
        rest('collects.json', {'collect': {'collection_id': cid, 'product_id': pid}})
    print(f'  added {len(handle_ids)} products')

    print('== handle -> id map ==')
    for h, pid in handle_ids.items():
        print(f'  {h} {pid}')


if __name__ == '__main__':
    os.makedirs('/tmp/purelane-art', exist_ok=True)
    main()
