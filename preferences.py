"""Personal settings; independent from tournament storage."""
from dataclasses import dataclass
from i18n import LANGUAGES
DEFAULT_FONT_SIZE = 11
LAYOUTS = {'combined':'Gecombineerd','tabs':'Tabbladen','separate':'Afzonderlijke vensters'}
THEMES = {'system':'Systeemstandaard','sage':'Saliegroen','blue':'Leisteenblauw','ivory':'Warm ivoor','graphite':'Donker grafiet'}
# window, base, alternate, header/button, text, border, selection, selected text
PALETTES = {
 'sage':('#e7ede5','#f7f9f4','#e8efe5','#c9d8c8','#293b31','#a8b8a5','#456a50','#ffffff'),
 'blue':('#e2e8ef','#f6f8fc','#e8eef5','#bccddd','#283c51','#a4b5c7','#416382','#ffffff'),
 'ivory':('#eee7db','#fdfaf4','#f1ebdf','#dacbb5','#493d30','#b8a890','#806142','#ffffff'),
 'graphite':('#25292d','#30363b','#292f34','#38434a','#e1e6e9','#62707b','#54738c','#ffffff'),
}
@dataclass(frozen=True)
class Preferences:
    language: str = 'nl'
    font_size: int = DEFAULT_FONT_SIZE
    theme: str = 'system'
    layout: str = 'combined'
    auto_board: bool = False
    last_rating_system: str = 'club'
    @staticmethod
    def has_saved(settings):
        return settings is not None and any(settings.value('ui/'+key,None) is not None for key in ('language','font_size','theme','layout','auto_board'))
    @classmethod
    def load(cls, settings):
        if settings is None: return cls()
        lang=settings.value('ui/language','nl'); theme=settings.value('ui/theme','system'); layout=settings.value('ui/layout','combined')
        rating=settings.value('ui/last_rating_system','club')
        try: size=int(settings.value('ui/font_size',DEFAULT_FONT_SIZE))
        except (ValueError,TypeError): size=DEFAULT_FONT_SIZE
        return cls(lang if lang in LANGUAGES else 'nl',size if 8<=size<=24 else DEFAULT_FONT_SIZE,theme if theme in THEMES else 'system',layout if layout in LAYOUTS else 'combined',str(settings.value('ui/auto_board',False)).strip().lower() in ('true','1'),rating if rating in ('club','elo') else 'club')
    def save(self,settings):
        if settings is not None:
            for k,v in [('language',self.language),('font_size',self.font_size),('theme',self.theme),('layout',self.layout),('auto_board',self.auto_board),('last_rating_system',self.last_rating_system)]:settings.setValue('ui/'+k,v)
            settings.sync()
