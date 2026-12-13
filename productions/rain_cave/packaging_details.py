"""Fictional packaging details for scene props, not retail nutrition data."""
from html import escape
from textwrap import wrap

def information_panel(brand, ingredients, calories, nutrients, serving, amount, storage):
    lines = wrap(ingredients, width=44)
    # Broken, non-standard bars intentionally cannot identify a retail product.
    bars=''.join(f'<rect x="{280+i*4}" y="{398+(i%3)*3}" width="{1+i%3}" height="{37-i%5*3}"/>' for i in range(43))
    text=lambda x,y,s,size=15: f'<text x="{x}" y="{y}" font-size="{size}">{escape(str(s))}</text>'
    rows=''.join(text(30,147+i*27,k)+text(220,147+i*27,v) for i,(k,v) in enumerate(nutrients))
    return '<rect width="512" height="512" fill="#f4efdE"/><g fill="#202821" font-family="sans-serif" text-anchor="start">'+text(25,32,brand.upper(),22)+text(25,63,'NUTRITION INFORMATION',19)+text(25,86,serving,13)+'<path d="M25 96H487M25 123H487M25 270H487" stroke="#202821" stroke-width="2"/>'+text(30,116,'Energy / Calories',16)+text(220,116,f'{calories} kcal',16)+rows+text(25,295,'INGREDIENTS',14)+''.join(text(25,316+i*19,line,14) for i,line in enumerate(lines))+text(25,377,storage,13)+text(25,410,amount,16)+text(25,434,'LOT WW01 / DATE ON BASE',12)+bars+text(280,452,'PROP • NON-SCANNABLE',11)+text(25,487,'FICTIONAL PROP DATA · WAXWORKS',11)+'</g>'
