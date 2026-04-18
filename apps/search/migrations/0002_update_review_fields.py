from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('search', '0001_initial'),
    ]

    operations = [
        migrations.RemoveField(model_name='review', name='stars'),
        migrations.AddField(
            model_name='review',
            name='rating',
            field=models.IntegerField(null=True),
        ),
        migrations.AddField(
            model_name='review',
            name='title',
            field=models.CharField(default='', max_length=255),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='review',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='officer_pics', verbose_name=''),
        ),
        migrations.AddField(
            model_name='review',
            name='videofile',
            field=models.FileField(blank=True, null=True, upload_to='officer_videos', verbose_name=''),
        ),
    ]
