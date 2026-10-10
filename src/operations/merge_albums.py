import itertools
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

from src.core.basemodel_similarity import albums_assignment
from src.core.basemodels import Album
from src.core.console import c_print, c_ask
from src.core.i18n import g_message
from src.core.storage import dump_albums_to_toml, load_albums_from_toml
from src.operations._common import interactively_match_albums

OPERATION_TITLE = g_message.UI_20260409_140000


def merge_albums():
    metadata_file = c_ask(g_message.UI_20260409_140001, return_type=Path)

    while True:
        albums: set[Album] = set(load_albums_from_toml(metadata_file))

        # domain to albums set
        n2as: dict[str, set[Album]] = defaultdict(set)
        for a in albums:
            for link in a.links:
                n2as[urlparse(link).netloc].add(a)

        # domain pair to albums set pair
        npair2aspair = {(n1, n2): (n2as[n1]-n2as[n2], n2as[n2]-n2as[n1]) 
                        for n1, n2 in itertools.combinations(n2as.keys(), 2)}
        c_print("\n".join(f"{str(i+1)}. {npair[0]}({len(aspair[0])}) <--> {npair[1]}({len(aspair[1])})" 
               for i, (npair, aspair) in enumerate(npair2aspair.items())))
        number = c_ask(g_message.UI_20260409_140005, choices=range(1, len(npair2aspair)+1), return_type=int)
        number -= 1

        # domain1, domain2, albums 1, albums 2
        n1, n2 = list(npair2aspair.keys())[number]
        as1, as2 = map(list, npair2aspair[(n1, n2)])

        # 调换变量顺序
        prefer = c_ask(g_message.UI_20260409_140002, choices=[n1, n2])
        if prefer == n2:
            n1, n2, as1, as2 = n2, n1, as2, as1

        # domain2 合并入 domain1
        row_ind, col_ind, _, __ = albums_assignment(as1, as2, filter_trackcount=True)
        a2candidates = {as1[r]: [as2[c]] for r, c in zip(row_ind, col_ind)}
        matched = interactively_match_albums(a2candidates)

        # 合并
        for a1, j in matched.items():
            a2 = a2candidates[a1][j]
            for field in ["catalognumber", "date", "album"]:
                if not getattr(a1, field) and getattr(a2, field):
                    setattr(a1, field, getattr(a2, field))
            if (not a1.tracks and a2.tracks) \
                or (not any(t.artist for t in a1.tracks) and any(t.artist for t in a2.tracks)):
                a1.tracks = a2.tracks
            a1.links = a1.links + a2.links

            albums.remove(a2)

        c_print(g_message.UI_20260409_140003.format(len(matched), n2, n1))
        dump_albums_to_toml(albums, metadata_file)
        c_print(g_message.UI_20260409_140004)



if __name__ == "__main__":
    merge_albums()

