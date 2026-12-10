"""Immutable OCR projections and image-quality checks; never biometric identity proof."""
from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError
from bankwise.core.errors import InvalidInputError
from bankwise.core.images import inspect_image

IDENTITY_FIELDS = {'full_name','national_id','birth_date','gender','address','occupation','expiry_date'}
def identity_fields(result):
    raw=result.get('fields',{})
    n=raw.get('national_id') or ''
    gender=('male' if int(n[12])%2 else 'female') if len(n)==14 and n.isascii() and n.isdigit() else ''
    return {'full_name':' '.join(str(raw.get(k) or '') for k in ('first_name','other_names')).strip(),
            'national_id':n,'birth_date':raw.get('birth_date') or result.get('derived',{}).get('birth_date_from_national_id') or '',
            'gender':gender,'address':' '.join(str(raw.get(k) or '') for k in ('address_line1','address_line2')).strip(),
            'occupation':raw.get('job') or '', 'expiry_date':raw.get('expiry_date') or ''}

def missing_identity(result):
    return [key for key,value in identity_fields(result).items() if not value]

def normalize_photo(content):
    inspect_image(content,5*1024*1024,12_000_000,240)
    try:
        with Image.open(BytesIO(content)) as image:
            image=ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((1600,1600))
            output=BytesIO(); image.save(output,'JPEG',quality=90)
            return output.getvalue()
    except (UnidentifiedImageError,OSError,ValueError): raise InvalidInputError('invalid selfie image') from None
