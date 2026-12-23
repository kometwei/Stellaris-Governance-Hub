"""Shared eligibility for colony management and local Arkship bonuses."""

# A mod may use the vanilla Ark colony or district set without registering
# its hull in is_arkship_ship. Do not include unrelated mobile colonies.
ARK = ('is_scope_type = ship exists = colony '
       'OR = { is_arkship_ship = yes is_planet_class = pc_ark uses_district_set = nomad }')
