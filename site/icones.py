"""Ícones do site: traço fino com preenchimento translúcido (no lugar dos emojis). O nome é o id da categoria."""
F = ' fill="currentColor" fill-opacity=".16"'
IC = {
    "inicio": f'<path d="M4 10.5 12 4l8 6.5V19a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19z"{F}/><path d="M9.5 20.5v-6h5v6"/>',
    "ofertas": f'<path d="M12.6 3.5H19A1.5 1.5 0 0 1 20.5 5v6.4a2 2 0 0 1-.6 1.4l-7 7a2 2 0 0 1-2.8 0L4.2 14a2 2 0 0 1 0-2.8l7-7a2 2 0 0 1 1.4-.7z"{F}/><circle cx="16" cy="8" r="1.3"/>',
    "celulares": f'<rect x="6.5" y="2.5" width="11" height="19" rx="2.8"{F}/><path d="M10.5 5.2h3"/>',
    "tvs": f'<rect x="2.5" y="4.5" width="19" height="12.5" rx="2"{F}/><path d="M8 20.5h8"/>',
    "notebooks": f'<rect x="4.5" y="4.5" width="15" height="10.5" rx="1.8"{F}/><path d="M2 18.5h20"/>',
    "tablets": f'<rect x="4.5" y="2.5" width="15" height="19" rx="2.5"{F}/><path d="M10.5 18.5h3"/>',
    "vestiveis": f'<rect x="6.5" y="6.5" width="11" height="11" rx="3.2"{F}/><path d="M9 6.5 9.6 2.5h4.8l.6 4M9 17.5l.6 4h4.8l.6-4M12 10v2.3l1.5 1"/>',
    "videogames": f'<path d="M7.5 7h9a5 5 0 0 1 4.9 4l.6 3.6a2.7 2.7 0 0 1-4.7 2.2L15.5 15h-7l-1.8 1.8A2.7 2.7 0 0 1 2 14.6L2.6 11a5 5 0 0 1 4.9-4z"{F}/><path d="M8.2 9.5v3M6.7 11h3M15.5 10.2h.01M17.3 12h.01"/>',
    "gerais": f'<path d="M5 8h14l1 11a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19z"{F}/><path d="M8.5 10.5V7a3.5 3.5 0 0 1 7 0v3.5"/>',
    "ar-e-clima": '<path d="M12 2.5v19M3.8 7.2l16.4 9.6M20.2 7.2 3.8 16.8M9.5 4.3 12 6.5l2.5-2.2M9.5 19.7l2.5-2.2 2.5 2.2M4.3 10.8l3.1-1-.6-3.3M19.7 13.2l-3.1 1 .6 3.3M19.7 10.8l-3.1-1 .6-3.3M4.3 13.2l3.1 1-.6 3.3"/>',
    "limpeza": f'<circle cx="12" cy="12" r="9"{F}/><circle cx="12" cy="9.5" r="2.5"/><path d="M5 15.5h14"/>',
    "banheiro": f'<path d="M5.5 11a6.5 6.5 0 0 1 13 0z"{F}/><path d="M12 4.5v-2M8 14.5v1.5M12 14.5v1.5M16 14.5v1.5M8 19.5V21M12 19.5V21M16 19.5V21"/>',
    "cozinha": f'<path d="M4.5 10h15v6a4 4 0 0 1-4 4h-7a4 4 0 0 1-4-4z"{F}/><path d="M2 11.5h2.5M19.5 11.5H22M8.5 7V4.5M12 7V3.5M15.5 7V4.5"/>',
    "seguranca": f'<path d="M12 2.8 19.5 6v5.5c0 4.6-3.1 8-7.5 9.7-4.4-1.7-7.5-5.1-7.5-9.7V6z"{F}/><path d="m9 11.8 2.2 2.2 4-4.2"/>',
    "casa-inteligente": f'<path d="M8.5 16.5c0-2-3-3.3-3-7a6.5 6.5 0 0 1 13 0c0 3.7-3 5-3 7z"{F}/><path d="M9.5 19h5M10.5 21.5h3"/>',
    "energia": f'<path d="M13 2.5 5 13.5h6l-1 8 8.5-11.5H12.5z"{F}/>',
    "internet": '<path d="M2.5 9.5a14 14 0 0 1 19 0M5.7 13a9.3 9.3 0 0 1 12.6 0M8.9 16.4a4.7 4.7 0 0 1 6.2 0"/><circle cx="12" cy="19.5" r=".8" fill="currentColor"/>',
    "lavanderia": f'<rect x="4" y="2.5" width="16" height="19" rx="2.5"/><circle cx="12" cy="13.5" r="4.8"{F}/><path d="M7.5 5.8h2M15.5 5.8h1"/>',
    "tv-e-antena": f'<rect x="2.5" y="8" width="19" height="12.5" rx="2"{F}/><path d="m8 3 4 5 4-5"/>',
    "audio": f'<path d="M4 15v-2.5a8 8 0 0 1 16 0V15"/><rect x="3" y="14" width="4.5" height="6.5" rx="1.8"{F}/><rect x="16.5" y="14" width="4.5" height="6.5" rx="1.8"{F}/>',
    "acessorios": f'<path d="M8 2.5v4M16 2.5v4"/><path d="M5.5 6.5h13V11a6.5 6.5 0 0 1-13 0z"{F}/><path d="M12 17.5v4"/>',
    "estrela": f'<path d="m12 3 2.7 5.7 6.3.8-4.6 4.3 1.2 6.2L12 17l-5.6 3 1.2-6.2L3 9.5l6.3-.8z"{F}/>',
    "busca": '<circle cx="11" cy="11" r="7"/><path d="m20.5 20.5-4.5-4.5"/>', "seta": '<path d="m9 5 7 7-7 7"/>',
    "baixa": '<path d="M12 5v14M6 13l6 6 6-6"/>', "play": f'<rect x="2.5" y="5" width="19" height="14" rx="4"{F}/><path d="m10 9 5 3-5 3z" fill="currentColor"/>',
    "sol": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M2.5 12h2M19.5 12h2M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
    "tela": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8"/>', "lua": '<path d="M20.5 13A8.5 8.5 0 1 1 11 3.5 6.7 6.7 0 0 0 20.5 13z"/>',
}
IC["x"] = '<path d="m6 6 12 12M18 6 6 18"/>'
IC.update(lupa=IC["busca"], iphone=IC["celulares"], mac=IC["notebooks"], ipads=IC["tablets"], watch=IC["vestiveis"])


def ic(n, t=24):
    return f'<svg class="ic" viewBox="0 0 24 24" width="{t}" height="{t}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IC.get(n) or IC["gerais"]}</svg>'
