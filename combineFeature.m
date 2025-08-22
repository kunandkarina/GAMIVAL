data_name = 'LIVE-Meta-Gaming';

load(['feat_files/', data_name, '_CNN_bicubic_feats_0815.mat'])
f = feats_mat;

load(['feat_files/', data_name, '_NSS_bicubic_feats_0815.mat'])

feats_mat = [feats_mat f];

save(['feat_files/', data_name, '_GAMIVAL_feats_0815.mat'], 'feats_mat');
