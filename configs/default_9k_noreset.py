ModelParams = dict(
    extra_mark = 'endonerf',
    camera_extent = 10
)

OptimizationParams = dict(
    coarse_iterations = 0,
    deformation_lr_init = 0.00016,
    deformation_lr_final = 0.0000016,
    deformation_lr_delay_mult = 0.01,
    iterations = 9000,
    percent_dense = 0.01,
    opacity_reset_interval = 1000000,
    position_lr_max_steps = 10000,
    prune_interval = 3000
)

ModelHiddenParams = dict(
    curve_num = 17,
    ch_num = 10,
    init_param = 0.01,
)
