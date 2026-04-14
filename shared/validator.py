def validate_and_fix(data):
    el_id = 1000
    for slide in data.get('immerslides', []):
        for key in ('left', 'center', 'right'):
            screen = slide.get('screens', {}).get(key, {})
            for el in screen.get('elements', []):
                if not el.get('id'):
                    el['id'] = el_id
                el_id += 1
                for f in ('positionX','positionY','width','height'):
                    if f in el:
                        el[f] = max(0.0, min(1.0, float(el[f])))
                if el.get('type') == 'text' or el.get('content'):
                    if _is_dark(el.get('font_color','#ffffff')):
                        el['font_color'] = '#ffffff'
                if 'order' not in el:
                    el['order'] = 1
    return data

def _is_dark(h):
    h = h.lstrip('#')
    if len(h) != 6:
        return False
    r,g,b = int(h[0:2],16),int(h[2:4],16),int(h[4:6],16)
    return (r*299+g*587+b*114)/1000 < 60
