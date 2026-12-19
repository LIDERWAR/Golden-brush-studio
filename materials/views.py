from django.shortcuts import get_object_or_404, render
from main.models import HomePageConfig
from main.security import safe_json_dumps
from .models import DecorativeMaterial


DIRECTION_FILTERS = {
    'coatings': {
        'label': 'Декоративные покрытия',
        'subtitle': 'Минеральные штукатурки, микроцемент, венецианская штукатурка и золочение',
        'card_desc': 'Венецианская штукатурка, микроцемент, авторские минеральные фактуры и золочение.',
        'cover': '/static/images/mat_mineral_plaster.jpg',
        'slugs': ('plasters', 'microcement', 'gilding', 'venetian'),
    },
    'murals': {
        'label': 'Роспись стен',
        'subtitle': 'Авторская художественная роспись и декоративные фрески в интерьере',
        'card_desc': 'Художественная интерьерная и монументальная роспись с ручной проработкой деталей.',
        'cover': '/static/images/mat_mural.jpg',
        'slugs': ('murals',),
    },
    'reliefs': {
        'label': 'Барельеф',
        'subtitle': 'Скульптурные барельефы, рельефные панно и объёмная пластика стен',
        'card_desc': 'Скульптурный настенный рельеф, авторская пластика и объёмные панно на объекте.',
        'cover': '/static/images/mat_basrelief.jpg',
        'slugs': ('reliefs',),
    },
}


def _dedupe_photos(photos):
    """Deduplicates photo dicts by URL while preserving display order."""
    seen = set()
    unique = []
    for ph in photos:
        url = (ph or {}).get('url') if isinstance(ph, dict) else None
        if not url or url in seen:
            continue
        seen.add(url)
        unique.append({'url': url, 'caption': ph.get('caption') or ''})
    return unique


def build_single_direction_window(materials_list):
    """Builds the single homepage showcase window with all uploaded coating/mural/relief photos."""
    photos = _dedupe_photos(
        ph for mat in materials_list for ph in (mat.get_photos() or [])
    )
    if not photos:
        photos = [{
            'url': '/static/images/mat_mineral_plaster.jpg',
            'caption': 'Декоративные покрытия, роспись стен и барельеф',
        }]

    return {
        'title': 'Декоративные покрытия, роспись стен и барельеф',
        'desc': 'Венецианская штукатурка, микроцемент, художественная роспись и скульптурный барельеф. Нажмите на окно, чтобы открыть галерею и рассмотреть работы детально.',
        'href': '/materials/?open=1',
        'cover': photos[0]['url'],
        'photos': photos,
        'photos_json': safe_json_dumps(photos),
    }


def _serialize_material(m):
    """Serializes DecorativeMaterial and its sample gallery for unified showcase modal (no prices)."""
    return {
        'id': m.id,
        'title': m.name,
        'slug': m.slug,
        'url': m.get_absolute_url(),
        'image': m.display_image,
        'photos': m.get_photos(),
        'badge': m.badge or '',
        'category_name': m.category.name if m.category else 'Декоративное покрытие',
        'short_desc': m.short_desc,
        'full_desc': m.full_desc,
        'composition': m.composition,
        'application_areas': m.application_areas,
        'fire_rating': m.fire_rating,
        'moisture_resistance': m.moisture_resistance,
    }


def material_list(request):
    """Витрина декоративных покрытий, росписи стен и барельефов с фильтрацией по направлениям."""
    category_key = (request.GET.get('category') or '').strip().lower()
    qs = (
        DecorativeMaterial.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('gallery_images')
        .order_by('order', 'id')
    )

    page_heading = 'Декоративные покрытия, роспись стен и барельеф'
    page_subtitle = 'Примеры фактур, росписи и барельефов на объектах'

    if category_key in DIRECTION_FILTERS:
        meta = DIRECTION_FILTERS[category_key]
        filtered = list(qs.filter(category__slug__in=meta['slugs']))
        if filtered:
            materials = filtered
        else:
            materials = list(qs)
        page_heading = meta['label']
        page_subtitle = meta['subtitle']
    elif category_key:
        filtered = list(qs.filter(category__slug=category_key))
        materials = filtered if filtered else list(qs)
        if filtered and filtered[0].category:
            page_heading = filtered[0].category.name
    else:
        materials = list(qs)

    unified_materials = [_serialize_material(m) for m in materials]
    home_config = HomePageConfig.get_solo()

    direction_tabs = [
        {'key': '', 'label': 'Все работы', 'url': '/materials/', 'active': category_key not in DIRECTION_FILTERS},
        {'key': 'coatings', 'label': 'Декоративные покрытия', 'url': '/materials/?category=coatings', 'active': category_key == 'coatings'},
        {'key': 'murals', 'label': 'Роспись стен', 'url': '/materials/?category=murals', 'active': category_key == 'murals'},
        {'key': 'reliefs', 'label': 'Барельеф', 'url': '/materials/?category=reliefs', 'active': category_key == 'reliefs'},
    ]

    context = {
        'materials': materials,
        'unified_materials': unified_materials,
        'unified_materials_json': safe_json_dumps(unified_materials),
        'home_config': home_config,
        'current_category': category_key,
        'page_heading': page_heading,
        'page_subtitle': page_subtitle,
        'direction_tabs': direction_tabs,
    }
    return render(request, 'materials/list.html', context)


def material_detail(request, slug):
    """Детальная страница материала / фактурного покрытия"""
    material = get_object_or_404(
        DecorativeMaterial.objects.select_related('category').prefetch_related('gallery_images'),
        slug=slug,
        is_active=True
    )
    related_materials = DecorativeMaterial.objects.filter(is_active=True).exclude(id=material.id).order_by('order', 'id')[:3]

    context = {
        'material': material,
        'material_photos': material.get_photos(),
        'related_materials': related_materials,
    }
    return render(request, 'materials/detail.html', context)
