from django.db import migrations
from main.admin_utils import is_raw_camera_title


def clean_camera_video_titles(apps, schema_editor):
    WorkshopVideo = apps.get_model('main', 'WorkshopVideo')
    for vid in WorkshopVideo.objects.all():
        if is_raw_camera_title(vid.title):
            vid.title = ''
            vid.save(update_fields=['title'])


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0013_alter_workshopvideo_options_and_more'),
    ]

    operations = [
        migrations.RunPython(clean_camera_video_titles, migrations.RunPython.noop),
    ]
