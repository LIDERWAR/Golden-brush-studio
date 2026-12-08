from django.shortcuts import render, get_object_or_404
from .models import DecorativeMaterial
from main.models import HomePageConfig
from main.security import safe_json_dumps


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
    """Витрина декоративных покрытий в формате единого окна со слайд-шоу и внутренней галереей (без цен)."""
    materials = list(
        DecorativeMaterial.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('gallery_images')
        .order_by('order', 'id')
    )
    unified_materials = [_serialize_material(m) for m in materials]
    home_config = HomePageConfig.get_solo()

    context = {
        'materials': materials,
        'unified_materials': unified_materials,
        'unified_materials_json': safe_json_dumps(unified_materials),
        'home_config': home_config,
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
