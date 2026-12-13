import mujoco
import numpy as np
from so101_sim.placement import place_cube_at_random
from so101_sim.tags import has_tags, randomize_table_tags

BARE_SCENE = """
<mujoco>
  <worldbody>
    <geom type="plane" size="1 1 0.05"/>
    <body name="pickup_object" pos="0.2 0 0.03">
      <freejoint name="pickup_object_free"/>
      <geom type="box" size="0.025 0.025 0.025"/>
    </body>
  </worldbody>
</mujoco>
"""


def bare_model():
    model = mujoco.MjModel.from_xml_string(BARE_SCENE)
    return model, mujoco.MjData(model)


def test_a_scene_without_tags_is_recognized():
    assert not has_tags(bare_model()[0])


def test_the_cube_is_still_placed_in_a_scene_without_tags():
    model, data = bare_model()
    place_cube_at_random(model, data, np.random.default_rng(0), (0.18, 0.30), (-60, 50))
    assert 0.17 < np.linalg.norm(data.body("pickup_object").xpos[:2]) < 0.31


def test_no_tag_is_moved_in_a_scene_without_tags():
    model, data = bare_model()
    randomize_table_tags(model, data, np.random.default_rng(0), (640, 480))
