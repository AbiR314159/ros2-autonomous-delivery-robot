from setuptools import find_packages, setup

package_name = 'delivery_robot_nav'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name],
        ),
        (
            'share/' + package_name,
            ['package.xml'],
        ),
        (
            'share/' + package_name + '/config',
            ['config/destinations.yaml'],
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='abi',
    maintainer_email='abi@example.com',
    description='Autonomous ROS 2 delivery robot navigation package',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'delivery_navigator = delivery_robot_nav.delivery_navigator:main',
            'delivery_mission = delivery_robot_nav.delivery_mission:main',
            'multi_stop_delivery = delivery_robot_nav.multi_stop_delivery:main',
        ],
    },
)
