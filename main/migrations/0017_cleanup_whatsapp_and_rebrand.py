from django.db import migrations


def cleanup_whatsapp_and_rebrand(apps, schema_editor):
    HomePageConfig = apps.get_model('main', 'HomePageConfig')
    for cfg in HomePageConfig.objects.all():
        updated = []
        if (cfg.whatsapp_url or '').strip().lower().startswith(('https://wa.me', 'http://wa.me', 'https://whatsapp.com')):
            cfg.whatsapp_url = ''
            updated.append('whatsapp_url')
        if (cfg.process_badge or '').strip() in ('Мастерская Golden Brush Studio', 'Мастерская Equipage Studio'):
            cfg.process_badge = 'Мастерская «ЭКИПАЖ»'
            updated.append('process_badge')
        if updated:
            cfg.save(update_fields=updated)

    ProjectDocument = apps.get_model('portal', 'ProjectDocument')
    for doc in ProjectDocument.objects.all():
        if 'Golden Brush Studio' in (doc.title or ''):
            doc.title = doc.title.replace('Golden Brush Studio', 'ЭКИПАЖ')
            doc.save(update_fields=['title'])


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0016_homepageconfig_about_image_and_more'),
        ('portal', '0004_clientaccount_consent_timestamp_and_more'),
    ]

    operations = [
        migrations.RunPython(cleanup_whatsapp_and_rebrand, migrations.RunPython.noop),
    ]
