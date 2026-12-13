import cv2

from so101_perception.markers import BOX_ID, CUBE_ID, main, marker_image, write_plates


def test_the_plate_of_each_target_decodes_to_its_id():
    detector = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
    for marker_id in (CUBE_ID, BOX_ID):
        _, ids, _ = detector.detectMarkers(marker_image(marker_id))
        assert ids.ravel().tolist() == [marker_id]


def test_the_plates_are_written_as_images_in_the_given_folder(tmp_path):
    paths = write_plates(tmp_path / "plates")
    assert [path.name for path in paths] == ["cube_marker.png", "box_marker.png"]
    assert all(cv2.imread(str(path)) is not None for path in paths)


def test_the_command_prints_the_files_it_wrote(tmp_path, capsys):
    main([str(tmp_path)])
    assert capsys.readouterr().out.count(".png") == 2
