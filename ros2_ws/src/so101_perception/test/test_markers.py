import cv2

from so101_perception.markers import PLATE_SIDE_M, TAG_IDS, TAG_SIDE_M, main, marker_image, write_plates


def test_each_tag_plate_decodes_to_its_id():
    detector = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    for marker_id in TAG_IDS:
        _, ids, _ = detector.detectMarkers(marker_image(marker_id))
        assert ids.ravel().tolist() == [marker_id]


def test_the_plate_is_larger_than_the_tag_by_its_white_margin():
    assert PLATE_SIDE_M > TAG_SIDE_M


def test_the_plates_are_written_as_images_in_the_given_folder(tmp_path):
    paths = write_plates(tmp_path / "plates")
    assert [path.name for path in paths] == [f"tag_{marker_id}.png" for marker_id in TAG_IDS]
    assert all(cv2.imread(str(path)) is not None for path in paths)


def test_the_command_prints_the_files_it_wrote(tmp_path, capsys):
    main([str(tmp_path)])
    assert capsys.readouterr().out.count(".png") == len(TAG_IDS)
